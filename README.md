# AI News Engine: two code samples

My news system runs several AI agents that pass work to each other and publish posts in 4 languages.
The public version of the whole system is here: [ai-news-engine](https://github.com/Archiewarious/ai-news-engine). These are two parts of the running code.

- [answer_check.py](answer_check.py): a broken model answer never reaches the next step. 3 attempts, then the job stops and I get an alert.
- [quote_check.py](quote_check.py): a fact stays only if its quote is really on the source page.

Comments and messages are translated from Russian. The samples need the rest of the system to run.

## License

Free for any noncommercial use under the [PolyForm Noncommercial License 1.0.0](LICENSE): use it, change it, share it. For commercial use, [open an issue](../../issues) to agree on terms.
