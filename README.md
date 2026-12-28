# MarketCloud AI Agent Showcase

Local Python / Streamlit dashboard of AI agents, driven by a Google Sheet.
Runs locally or on Streamlit Community Cloud; no AI API is needed.

## Run

From the project folder:

```sh
.venv/bin/python -m streamlit run app.py
```

Open http://localhost:8501. Refresh an existing session after changes; restart
Streamlit if a theme change does not appear.

## Local setup

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The Google Sheet URL is a secret and is not in the repository. Create
`.streamlit/secrets.toml` (git-ignored) containing:

```toml
MARKETCLOUD_SHEET_URL = "https://docs.google.com/spreadsheets/d/<sheet-id>/export?format=csv&gid=<dashboard-tab-gid>"
```

Without it the app still runs, showing the saved copy in `data/agents.json`.

## Deploy to Streamlit Community Cloud

1. Sign in at https://share.streamlit.io with the GitHub account that owns
   this repository.
2. **Create app** -> **Deploy a public app from GitHub**. Choose this
   repository, branch `main`, main file path `app.py`.
3. Open **Advanced settings** and choose Python 3.12 or later. In **Secrets**,
   paste the `MARKETCLOUD_SHEET_URL = "..."` line from above.
4. **Deploy**. Dependencies come from `requirements.txt` and the theme comes
   from `.streamlit/config.toml`.

Sheet edits then appear on the deployed app the same way as locally (within a
minute or two, or via **Refresh now**). Code changes pushed to `main` redeploy
automatically. To change the sheet URL later, edit the app's Secrets. Streamlit
restarts the app.

## Catalogue (Google Sheet)

The agents shown come only from the **Dashboard** tab of the MarketCloud Google
Sheet (URL in the `MARKETCLOUD_SHEET_URL` secret). The sheet must stay shared as "Anyone with the
link: Viewer". Columns are matched by header name, in any order:
Agent Name, Description, Built By, Status, Video Links, AWS Hosted URL.

- **Updates:** an open page checks the sheet every 60 seconds and redraws if
  something changed, so edits appear without reloading (allow a minute or two).
  To update immediately, press **Refresh now** above the search box. The line
  beside it shows when the sheet was last read, in the viewer's time zone.
- **Links:** AWS Hosted URL becomes the **Launch agent** button. Video Links
  become **Watch demo video** buttons. Put several videos on separate lines
  in the cell. Only `https://` links are used. Empty cells show "coming soon".
- **Status:** use Done, In Progress, or To Do (shown as Built, In progress,
  and Planned).
- **Offline fallback:** every successful read is saved to `data/agents.json`.
  If the sheet cannot be reached, the app shows that saved copy and says so
  above the search box. To refresh the saved copy by hand before a demo, run:

```sh
.venv/bin/python scripts/sync_sheet.py
```

The sheet has no category/icon columns. Categories and Lucide icons are
assigned by agent name in `PRESENTATION` in `catalogue.py`. New agents get a
generic "AI Agents" category and robot icon until they are added there.

## Icons and styling

Lucide SVGs live in `assets/icons/`, alongside their license. They work offline;
the application needs no JavaScript package or external icon service.
`styles/style.css` contains the design and responsive layout.
`.streamlit/config.toml` sets the native controls' light theme.

Tiles use native buttons for mouse and keyboard activation. CSS targets keyed
containers; the button overlay and responsive columns also depend on Streamlit's
element structure, so visually recheck them after a Streamlit upgrade.

## Verify

```sh
.venv/bin/python -m unittest discover -s tests
```

Tests run offline from the saved copy and cover sheet parsing, link safety,
the offline fallback, every dialog, search, filters, and empty results. Check desktop and mobile layouts in a browser as well.
