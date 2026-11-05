# LSEG Physical Palm Oil Price News Email

A Python script that watches LSEG (Refinitiv) news for physical palm oil price stories and emails new ones as an HTML digest.

## How it works

1. Connects to LSEG through the `lseg.data` library and reads the latest news stories.
2. Keeps only stories about physical palm oil prices, using keyword rules in `is_physical_price_story()`.
3. Stores the IDs of stories already sent in a local JSON state file, so each story is emailed only once.
4. Sends the selected stories as an HTML email through Office 365 SMTP, to CC and BCC recipients.

## Setup

```bash
pip install lseg.data beautifulsoup4
```

- You need access to LSEG Workspace or the LSEG Data Platform.
- Fill in `SENDER_EMAIL` and `SENDER_PASSWORD` locally. Better still, read them from environment variables. Never commit real credentials.

## Run

```bash
python SOP_Physical_price.py
```

Schedule it with Windows Task Scheduler or cron for regular updates.

## Tech

Python · LSEG Data Library · BeautifulSoup · SMTP / HTML email

Part of [BoonWui's portfolio](https://boonwui.github.io).
