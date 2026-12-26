"""Pull the Dashboard tab of the Google Sheet into data/agents.json now.

The running app does this automatically; use this to refresh the saved copy
by hand, e.g. before a demo on an unreliable network.

Usage: .venv/bin/python scripts/sync_sheet.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import catalogue  # noqa: E402

if __name__ == "__main__":
    agents = catalogue.fetch_sheet()
    catalogue.save(agents)
    print(f"Saved {len(agents)} agents from the sheet to data/agents.json.")
