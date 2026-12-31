# AI News Engine: two code samples

My news system runs several AI agents that pass work to each other and publish posts in 4 languages.
The open version of the whole system is here: [channelworks-open](https://github.com/Archiewarious/channelworks-open). These are two parts of the running code.

- [answer_check.py](answer_check.py): a broken model answer never reaches the next step. 3 attempts, then the job stops and I get an alert.
- [quote_check.py](quote_check.py): a fact stays only if its quote is really on the source page.

Comments and messages are translated from Russian. The samples need the rest of the system to run.
