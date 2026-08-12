#!/usr/bin/env python3
import json
import os
import signal
import smtplib
import sys
from datetime import date, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import lseg.data as ld  # pip install lseg.data
from bs4 import BeautifulSoup  # pip install beautifulsoup4

# Ignore Ctrl+C (SIGINT)
signal.signal(signal.SIGINT, signal.SIG_IGN)


# --- Configuration -----------------------------------------------------------
STATE_FILE = "sent_state.json"
LSEG_APP_KEY = ""
WORKSPACE_NAME = "workspace"

# --- SMTP Credentials & Server Settings --------------------------------------
SMTP_SERVER = "smtp.office365.com"
SMTP_PORT = 587  # Standard TLS Port

SENDER_EMAIL = ""
SENDER_PASSWORD = ""

BCC_ADDR         = [""]
CC_ADDR         = [""]


# --- State Load/Save ----------------------------------------------------------
def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


# --- Filter Logic -------------------------------------------------------------
def is_physical_price_story(text: str) -> bool:
    must_have = [
        "MALAYSIAN CRUDE PALM OIL",
        "RBD PALM OLEIN",
        "INDONESIAN CPO",
        "BID",
        "ASK",
    ]
    t = text.upper()
    return all(kw in t for kw in must_have)


# --- Direct SMTP Email Function ----------------------------------------------
def send_email_html(bcc, cc, subject, html_body):
    """Sends an email directly via SMTP with CC and BCC (no primary TO address)."""
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL

    # Set visible CC header
    if cc:
        msg["Cc"] = ", ".join(cc)

    # Note: Do NOT set msg['Bcc'] header so hidden recipients remain private.
    msg["Subject"] = subject
    msg.attach(MIMEText(html_body, "html"))

    # Combine all target delivery addresses (CC + BCC) for the transport envelope
    all_recipients = cc + bcc
    all_recipients = [
        addr.strip() for addr in all_recipients if addr and addr.strip()
    ]

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.ehlo()
        server.starttls()
        server.ehlo()

        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, all_recipients, msg.as_string())
        server.quit()
    except Exception as e:
        print(f"[ERROR] Failed to send email via SMTP: {e}")


# --- Initialize LSEG Session --------------------------------------------------
session = ld.session.desktop.Definition(
    name=WORKSPACE_NAME, app_key=LSEG_APP_KEY
).get_session()
session.open()
ld.session.set_default(session)

# --- Fetch Headlines ----------------------------------------------------------
df_MY = ld.news.get_headlines("Malaysian physical palm oil prices", count=3)
df_Indo = ld.news.get_headlines("Indonesia physical palm oil prices", count=1)
df_EU = ld.news.get_headlines("European vegetable oil prices", count=1)

# --- Select + Filter MY Story -------------------------------------------------
selected_my_story = None
selected_my_headline = None
selected_my_version = None

for idx, sid in df_MY["storyId"].items():
    html = ld.news.get_story(sid, format=ld.news.Format.HTML)
    text = BeautifulSoup(html, "html.parser").get_text()
    if is_physical_price_story(text):
        selected_my_story = html
        selected_my_headline = df_MY.at[idx, "headline"]
        selected_my_version = str(idx)  # idx is the versionCreated timestamp
        break

# Fallback: just use the first if none matched
if not selected_my_story:
    idx0 = df_MY.index[0]
    selected_my_story = ld.news.get_story(
        df_MY.storyId.iloc[0], format=ld.news.Format.HTML
    )
    selected_my_headline = df_MY.headline.iloc[0]
    selected_my_version = str(idx0)

# --- Select INDO Story (no filter) --------------------------------------------
indo_idx = df_Indo.index[0]
selected_indo_story = ld.news.get_story(
    df_Indo.storyId.iloc[0], format=ld.news.Format.HTML
)
selected_indo_headline = df_Indo.headline.iloc[0]
selected_indo_version = str(indo_idx)

# --- Select EU Story (no filter) --------------------------------------------
eu_idx = df_EU.index[0]
selected_eu_story = ld.news.get_story(
    df_EU.storyId.iloc[0], format=ld.news.Format.HTML
)
selected_eu_headline = df_EU.headline.iloc[0]
selected_eu_version = str(eu_idx)

# --- Load last sent versions --------------------------------------------------
state = load_state()
last_my_version = state.get("my_version")
last_indo_version = state.get("indo_version")
last_eu_version = state.get("eu_version")

# --- Compare timestamps -------------------------------------------------------
current_my_dt = datetime.fromisoformat(selected_my_version)
current_indo_dt = datetime.fromisoformat(selected_indo_version)
current_eu_dt = datetime.fromisoformat(selected_eu_version)

should_send_my = (not last_my_version) or (
    current_my_dt > datetime.fromisoformat(last_my_version)
)
should_send_indo = (not last_indo_version) or (
    current_indo_dt > datetime.fromisoformat(last_indo_version)
)
should_send_eu = (not last_eu_version) or (
    current_eu_dt > datetime.fromisoformat(last_eu_version)
)

# --- Send Emails if New -------------------------------------------------------
today = date.today().strftime("%Y-%m-%d")

if should_send_my:
    body = (
        f"<p>Hi Team,</p>\n"
        f"{selected_my_story}\n"
        f"<p>Regards,<br/>UOB Kay Hian Derivatives Team</p>"
    )
    send_email_html(BCC_ADDR, CC_ADDR, f"{selected_my_headline}", body)
    print("MY story email sent!")
    state["my_version"] = selected_my_version
else:
    print("No new MY story; skipping.")

if should_send_indo:
    body = (
        f"<p>Hi Team,</p>\n"
        f"{selected_indo_story}\n"
        f"<p>Regards,<br/>UOB Kay Hian Derivatives Team</p>"
    )
    send_email_html(BCC_ADDR, CC_ADDR, f"{selected_indo_headline}", body)
    print("Indo story email sent!")
    state["indo_version"] = selected_indo_version
else:
    print("No new Indo story; skipping.")

if should_send_eu:
    body = (
        f"<p>Hi Team,</p>\n"
        f"{selected_eu_story}\n"
        f"<p>Regards,<br/>UOB Kay Hian Derivatives Team</p>"
    )
    send_email_html(BCC_ADDR, CC_ADDR, selected_eu_headline, body)
    print("EU story email sent!")
    state["eu_version"] = selected_eu_version
else:
    print("No new EU story; skipping.")

# --- Persist state & clean up -------------------------------------------------
save_state(state)
session.close()