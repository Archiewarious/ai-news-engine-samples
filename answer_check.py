"""Excerpt from my running news system (app/llm/jobs.py): how a broken model answer is stopped.

It needs the rest of the system to run. Comments and messages are translated from Russian.
"""

MAX_ATTEMPTS = 3


async def apply_result(conn: asyncpg.Connection, job: asyncpg.Record, message, *,
                       alert: Alert | None = None, batch: bool | None = None) -> bool:
    """Check the model's answer before the next step gets it. A bad answer goes to a retry."""
    batch = job["mode"] == "batch" if batch is None else batch
    problem = None
    async with conn.transaction():
        status = await conn.fetchval("SELECT status FROM llm_jobs WHERE id = $1 FOR UPDATE", job["id"])
        await _add_usage(conn, job, message, batch=batch)
        if status not in ACTIVE:
            return False
        await conn.execute("UPDATE llm_jobs SET response = $2::jsonb WHERE id = $1",
                           job["id"], json.dumps(message.model_dump(mode="json"), ensure_ascii=False))

        if message.stop_reason == "refusal":
            details = message.stop_details
            category = getattr(details, "category", None) if details else None
            problem = f"refusal: {category}"
            await _fail(conn, job, problem)
        elif message.stop_reason == "max_tokens":
            await conn.execute(
                "UPDATE llm_jobs SET request = jsonb_set(request, '{max_tokens}',"
                " to_jsonb(LEAST($2::int, (request->>'max_tokens')::int * 2))) WHERE id = $1",
                job["id"], MAX_TOKENS_CAP)
            await _retry(conn, job, "answer was cut off (max_tokens)", None)
        elif message.stop_reason == "schema_enforcement_failed":
            # the JSON may still parse, but it doesn't match the schema, so the next step must not get it
            await _retry(conn, job, "answer doesn't match the schema", None)
        else:
            data = _json_from(message)
            if data is None:
                await _retry(conn, job, "invalid JSON in the answer", None)
            else:
                try:
                    async with conn.transaction():
                        await HANDLERS[job["kind"]](conn, job, data)
                        await transition(conn, "llm_jobs", job["id"], ACTIVE, "done", error=None,
                                         finished_at=datetime.now(timezone.utc))
                except RetrySync as e:   # the step is rolled back, retry without batching
                    log.warning("job %s: %s, retry without batching", job["id"], e)
                    await _retry(conn, job, str(e), None, sync=True)
                except Exception as e:   # the step is rolled back, the job goes to a retry
                    log.exception("job %s: step %s failed", job["id"], job["kind"])
                    await _retry(conn, job, f"step: {e!r}", None)
    final = await conn.fetchrow("SELECT status, error FROM llm_jobs WHERE id = $1", job["id"])
    if final["status"] == "error":
        await _alert(conn, job, final["error"] or problem or "", alert)
    return True


def _json_from(message) -> dict | None:
    """The JSON object from the last text block, or None."""
    text = next((b.text for b in reversed(message.content) if b.type == "text"), None)
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


async def _retry(conn: asyncpg.Connection, job: asyncpg.Record, error: str, alert: Alert | None, *,
                 sync: bool = False) -> bool:
    """Ask again. After MAX_ATTEMPTS the job is marked as failed and I get an alert."""
    attempts = await conn.fetchval("SELECT attempts FROM llm_jobs WHERE id = $1", job["id"]) + 1
    if attempts >= MAX_ATTEMPTS:
        done = await _fail(conn, job, error, attempts=attempts)
        if done:
            await _alert(conn, job, error, alert)
        return done
    return await transition(conn, "llm_jobs", job["id"], ACTIVE, "queued", attempts=attempts, error=error,
                            batch_id=None, **({"mode": "sync"} if sync else {}))
