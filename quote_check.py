"""Excerpt from my running news system (app/pipeline): every fact needs a quote that is really on the source page.

`verify` needs the rest of the system to run. Comments and messages are translated from Russian.
"""
import re
import unicodedata

_ICON, _INVISIBLE = "Co", frozenset({"Cf", "Cn"})
_QUOTE_MARKS = str.maketrans({c: None for c in "\"'«»„“”‘’`"} | {c: "-" for c in "—–‑"})
_ELLIPSIS = re.compile(r"…|\.\.\.")


async def verify(fetcher: Fetcher, items: list[dict]) -> tuple[list[dict], list[dict]]:
    """(kept, dropped): a fact stays only if its quote is on the page it links to."""
    kept, dropped = [], []
    for it in items:
        texts = await page_texts(fetcher, it["url"])
        text = next((t for t in texts if quote_on_page(it["quote"], t)), None)
        if text is None:
            dropped.append({**it, "why": "quote is not on the page" if texts else "page didn't load"})
        else:
            kept.append({**it, "excerpt": excerpt(text, it["quote"])})
    return kept, dropped


def quote_on_page(quote: str, text: str) -> bool:
    """Same search, then once more without spaces: some pages split words between lines."""
    return quote_found(quote, text) or quote_found("".join(quote.split()), "".join(text.split()))


def quote_found(quote: str, materials_text: str) -> bool:
    """The quote is in the text word for word. Case, spaces, quote marks and dashes don't matter.
    With "…" inside the quote, every part must be found."""
    text = _norm(materials_text)
    parts = [_norm(x) for x in _ELLIPSIS.split(quote)]
    return any(parts) and all(x in text for x in parts if x)


def _norm(text: str) -> str:
    return " ".join(comparable(text).translate(_QUOTE_MARKS).split()).casefold()


def comparable(text: str) -> str:
    """Unicode NFKC, without invisible characters."""
    return "".join(" " if (cat := unicodedata.category(ch)) == _ICON else "" if cat in _INVISIBLE else ch
                   for ch in unicodedata.normalize("NFKC", text))
