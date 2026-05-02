"""
Gmail No-Reply Cleaner Agent

This script moves received Gmail threads out of the Inbox when the user has not
replied after a configured number of days. It applies a Gmail label and,
optionally, archives the thread by removing the INBOX label.

Author: Your Name
License: MIT
"""

import json
import os
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
CONFIG_FILE = "config.json"
DEFAULT_CONFIG_FILE = "config.example.json"
TOKEN_FILE = "token.json"
CREDENTIALS_FILE = "credentials.json"


@dataclass
class AgentConfig:
    my_email: str
    label_name: str
    older_than_days: int
    max_threads: int
    archive_after_labeling: bool
    dry_run: bool


def load_config() -> AgentConfig:
    """Load runtime settings from config.json."""
    config_path = CONFIG_FILE if os.path.exists(CONFIG_FILE) else DEFAULT_CONFIG_FILE

    with open(config_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    my_email = data.get("my_email", "").strip().lower()
    if not my_email or my_email == "your_email@gmail.com":
        raise ValueError(
            "Please create config.json from config.example.json and set your Gmail address."
        )

    return AgentConfig(
        my_email=my_email,
        label_name=data.get("label_name", "No Reply Sent - Over 5 Days"),
        older_than_days=int(data.get("older_than_days", 5)),
        max_threads=int(data.get("max_threads", 100)),
        archive_after_labeling=bool(data.get("archive_after_labeling", True)),
        dry_run=bool(data.get("dry_run", True)),
    )


def authenticate_gmail():
    """Authenticate to Gmail API using OAuth Desktop App credentials."""
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    "credentials.json was not found. Download it from Google Cloud "
                    "OAuth Client ID credentials and place it in this folder."
                )

            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def get_header(headers: List[Dict[str, str]], name: str) -> str:
    """Return a message header value by name."""
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def get_or_create_label(service: Any, label_name: str) -> str:
    """Return Gmail label ID, creating the label if it does not exist."""
    labels = service.users().labels().list(userId="me").execute().get("labels", [])

    for label in labels:
        if label.get("name") == label_name:
            return label["id"]

    label_body = {
        "name": label_name,
        "labelListVisibility": "labelShow",
        "messageListVisibility": "show",
    }

    created_label = service.users().labels().create(
        userId="me",
        body=label_body,
    ).execute()

    return created_label["id"]


def list_candidate_threads(service: Any, config: AgentConfig) -> List[Dict[str, str]]:
    """
    Find Inbox threads older than the configured threshold.

    The label exclusion prevents reprocessing threads already moved by this agent.
    """
    query = f'in:inbox older_than:{config.older_than_days}d -label:"{config.label_name}"'

    response = service.users().threads().list(
        userId="me",
        q=query,
        maxResults=config.max_threads,
    ).execute()

    return response.get("threads", [])


def parse_message_datetime(headers: List[Dict[str, str]]):
    """Parse the Date header into a datetime object."""
    date_header = get_header(headers, "Date")
    if not date_header:
        return None

    try:
        return parsedate_to_datetime(date_header)
    except Exception:
        return None


def get_thread_metadata(service: Any, thread_id: str) -> Dict[str, Any]:
    """Read the thread metadata needed to determine whether the user replied."""
    return service.users().threads().get(
        userId="me",
        id=thread_id,
        format="metadata",
        metadataHeaders=["From", "Date", "Subject"],
    ).execute()


def get_thread_subject(thread: Dict[str, Any]) -> str:
    """Return the subject from the first message in a Gmail thread."""
    messages = thread.get("messages", [])
    if not messages:
        return "(No subject)"

    headers = messages[0].get("payload", {}).get("headers", [])
    return get_header(headers, "Subject") or "(No subject)"


def user_replied_after_latest_incoming(thread: Dict[str, Any], my_email: str) -> bool:
    """
    Determine whether the user replied after the latest incoming message.

    Returns True when the latest incoming message has a later reply from the user.
    Returns False when there is an incoming message and no user reply after it.
    """
    incoming_dates = []
    my_reply_dates = []

    for message in thread.get("messages", []):
        headers = message.get("payload", {}).get("headers", [])
        from_header = get_header(headers, "From").lower()
        message_date = parse_message_datetime(headers)

        if message_date is None:
            continue

        if my_email in from_header:
            my_reply_dates.append(message_date)
        else:
            incoming_dates.append(message_date)

    if not incoming_dates:
        return True

    latest_incoming = max(incoming_dates)

    return any(reply_date > latest_incoming for reply_date in my_reply_dates)


def move_thread(service: Any, thread_id: str, label_id: str, archive: bool) -> None:
    """Apply the configured label and optionally remove the thread from the Inbox."""
    body = {"addLabelIds": [label_id]}

    if archive:
        body["removeLabelIds"] = ["INBOX"]

    service.users().threads().modify(
        userId="me",
        id=thread_id,
        body=body,
    ).execute()


def run_agent() -> None:
    """Main agent workflow."""
    config = load_config()
    service = authenticate_gmail()
    label_id = get_or_create_label(service, config.label_name)
    candidate_threads = list_candidate_threads(service, config)

    moved_count = 0
    skipped_count = 0

    print("Gmail No-Reply Cleaner Agent")
    print("--------------------------------")
    print(f"Label: {config.label_name}")
    print(f"Older than: {config.older_than_days} days")
    print(f"Dry run: {config.dry_run}")
    print(f"Candidate threads found: {len(candidate_threads)}")
    print()

    for item in candidate_threads:
        thread_id = item["id"]
        thread = get_thread_metadata(service, thread_id)
        subject = get_thread_subject(thread)

        if user_replied_after_latest_incoming(thread, config.my_email):
            skipped_count += 1
            print(f"SKIP: Reply found after latest incoming message | {subject}")
            continue

        moved_count += 1
        if config.dry_run:
            print(f"DRY RUN: Would move | {subject}")
        else:
            move_thread(
                service=service,
                thread_id=thread_id,
                label_id=label_id,
                archive=config.archive_after_labeling,
            )
            print(f"MOVED: {subject}")

    print()
    print("Summary")
    print("-------")
    print(f"Moved or would move: {moved_count}")
    print(f"Skipped: {skipped_count}")


if __name__ == "__main__":
    try:
        run_agent()
    except HttpError as error:
        print(f"Gmail API error: {error}")
    except Exception as error:
        print(f"Error: {error}")
