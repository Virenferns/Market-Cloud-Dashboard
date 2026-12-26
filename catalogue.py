"""Load the agent catalogue from the Google Sheet "Dashboard" tab.

The sheet is the single source of truth. Each successful read is saved to
data/agents.json, which is used whenever the sheet cannot be reached.
"""
import csv
import io
import json
import os
import re
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
SAVED_COPY = BASE_DIR / "data/agents.json"
SECRET_NAME = "MARKETCLOUD_SHEET_URL"


def _sheet_url():
    """The sheet's CSV export URL, kept out of the repo.

    Read from the MARKETCLOUD_SHEET_URL environment variable, else from
    Streamlit secrets (.streamlit/secrets.toml locally, the app's Secrets
    settings on Streamlit Community Cloud). Empty means: saved copy only.
    """
    if SECRET_NAME in os.environ:
        return os.environ[SECRET_NAME].strip()
    try:
        import streamlit as st
        return str(st.secrets.get(SECRET_NAME, "")).strip()
    except Exception:  # no secrets file configured
        return ""


SHEET_CSV_URL = _sheet_url()

# Sheet header (normalised) -> catalogue field. Column order does not matter.
COLUMNS = {
    "agent name": "name",
    "description": "description",
    "built by": "built_by",
    "status": "status",
    "video links": "video_links",
    "aws hosted url": "url",
}
STATUSES = {"done": "Done", "in progress": "In Progress", "to do": "To Do"}

# Presentation only: the sheet has no category/icon columns, so they are chosen
# by agent name. Agents not listed here get DEFAULT_PRESENTATION.
DEFAULT_PRESENTATION = ("AI Agents", "bot")
PRESENTATION = {
    "kyc": ("Financial Services", "shield-check"),
    "uk tax intelligence agent": ("Financial Services", "calculator"),
    "clinical trials agent": ("Healthcare", "flask-conical"),
    "legal assistant": ("Legal & Governance", "scale"),
    "city council agent": ("Council Services", "landmark"),
    "school agent": ("Education", "graduation-cap"),
    "healthcare patient assistant": ("Healthcare", "stethoscope"),
    "uk energy intelligence agent": ("Energy", "zap"),
    "marketcloud ai assistant": ("Business Operations", "bot"),
}


class SheetError(Exception):
    pass


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip().casefold()


def https_links(text):
    """Split a cell into links, keeping only well-formed https:// URLs."""
    return [part for part in re.split(r"[\s,]+", text or "")
            if re.fullmatch(r"https://[^\s<>\"']+", part)]


def parse_sheet(csv_text):
    rows = list(csv.reader(io.StringIO(csv_text)))
    if not rows:
        raise SheetError("The sheet is empty.")
    header = [COLUMNS.get(_clean(cell)) for cell in rows[0]]
    if "name" not in header:
        raise SheetError("The sheet has no 'Agent Name' column.")
    agents, seen = [], set()
    for row in rows[1:]:
        values = {field: cell.strip() for field, cell in zip(header, row) if field}
        name = values.get("name", "")
        if not name:
            continue
        identifier = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "agent"
        base, n = identifier, 2
        while identifier in seen:
            identifier, n = f"{base}-{n}", n + 1
        seen.add(identifier)
        category, icon = PRESENTATION.get(_clean(name), DEFAULT_PRESENTATION)
        status = values.get("status", "")
        links = https_links(values.get("url"))
        agents.append(dict(
            id=identifier, name=name, category=category, icon=icon,
            description=values.get("description", ""),
            built_by=values.get("built_by", ""),
            status=STATUSES.get(_clean(status), status or "To Do"),
            video_links=https_links(values.get("video_links")),
            url=links[0] if links else None,
        ))
    return agents


def fetch_sheet(url=None, timeout=10):
    url = url or SHEET_CSV_URL
    if not url:
        raise SheetError(f"No sheet URL configured. Set {SECRET_NAME} in .streamlit/secrets.toml.")
    response = requests.get(url, timeout=timeout)
    if response.status_code != 200 or "text/csv" not in response.headers.get("content-type", ""):
        raise SheetError("The sheet could not be read. Check it is shared as 'Anyone with the link: Viewer'.")
    return parse_sheet(response.content.decode("utf-8-sig"))


def load_saved():
    return json.loads(SAVED_COPY.read_text(encoding="utf-8"))


def save(agents):
    text = json.dumps(agents, indent=2, ensure_ascii=False) + "\n"
    if not SAVED_COPY.is_file() or SAVED_COPY.read_text(encoding="utf-8") != text:
        SAVED_COPY.write_text(text, encoding="utf-8")


def load_agents():
    """Return (agents, live). live is False when the saved copy was used."""
    if SHEET_CSV_URL:
        try:
            agents = fetch_sheet()
        except (requests.RequestException, SheetError, UnicodeDecodeError):
            return load_saved(), False
        try:
            save(agents)
        except OSError:
            pass  # read-only hosting: still show the live data, just don't cache it
        return agents, True
    return load_saved(), False
