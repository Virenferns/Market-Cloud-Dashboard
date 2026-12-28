import base64
import json
from html import escape
from pathlib import Path

import streamlit as st

import catalogue

st.set_page_config(page_title="MarketCloud | AI Agent Showcase", page_icon="☁️", layout="wide",
                   initial_sidebar_state="collapsed")
BASE_DIR = Path(__file__).resolve().parent
st.html(f"<style>{(BASE_DIR / 'styles/style.css').read_text(encoding='utf-8')}</style>")


@st.cache_data
def icon_svg(name):
    # Only serve icons bundled with the app, never user-supplied HTML.
    path = BASE_DIR / "assets/icons" / f"{Path(name).name}.svg"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


@st.cache_data(ttl=60, show_spinner=False)
def load_catalogue():
    # Re-reads the Google Sheet at most once a minute; Refresh forces it sooner.
    return catalogue.load_agents()


with st.sidebar:
    st.markdown("**Catalogue data**")
    st.caption("Agents come from the Dashboard tab of the Google Sheet and update automatically within a minute of a sheet edit.")
    if st.button("Refresh from sheet", key="refresh_sheet", use_container_width=True):
        load_catalogue.clear()

try:
    agents, live = load_catalogue()
except (OSError, json.JSONDecodeError):
    st.error("The agent catalogue could not be loaded from the sheet or data/agents.json.")
    st.stop()

with st.sidebar:
    if live:
        st.caption("Source: Google Sheet (live).")
    else:
        st.warning("The Google Sheet could not be reached, so the last saved copy is shown.")

STATUS_LABELS = {"Done": "Built", "In Progress": "In progress", "To Do": "Planned"}
STATUS_CLASSES = {"Done": "built", "In Progress": "progress", "To Do": "planned"}


@st.dialog("Agent overview")
def show_agent(agent):
    st.html(f'<div class="dialog-icon" aria-hidden="true">{icon_svg(agent["icon"])}</div>')
    st.subheader(agent["name"])
    st.caption(f'{agent["category"]} · {STATUS_LABELS.get(agent["status"], agent["status"])}')
    st.markdown("### About this agent")
    if agent.get("description"):
        st.write(agent["description"])
    else:
        st.info("Description awaiting confirmation.")
    if agent.get("built_by"):
        st.caption(f'Built by {agent["built_by"]}')
    if agent.get("url"):
        st.link_button("Launch agent", agent["url"], type="primary", use_container_width=True)
    else:
        st.info("Agent access link coming soon.")
    videos = agent.get("video_links") or []
    for number, video in enumerate(videos, start=1):
        label = "Watch demo video" if len(videos) == 1 else f"Watch demo video {number}"
        st.link_button(label, video, use_container_width=True)
    if not videos:
        st.info("Demo video coming soon.")


LOGO = base64.b64encode((BASE_DIR / "assets/brand/marketcloud-logo.png").read_bytes()).decode()
st.html(f'''<header class="showcase-header">
    <div class="header-top">
        <div class="brand">Market<span>Cloud</span><span class="brand-divider"> / </span><span class="brand-label">AI portfolio</span></div>
        <img class="header-logo" src="data:image/png;base64,{LOGO}" alt="Market Cloud logo">
    </div>
    <div class="eyebrow">INTELLIGENCE IN ACTION</div>
    <h1>Meet your next AI agent.</h1>
    <p>Explore practical AI solutions for your industry. Select an agent to discover what it can do.</p>
</header>''')

built_count = sum(a["status"] == "Done" for a in agents)
progress_count = sum(a["status"] == "In Progress" for a in agents)
planned_count = sum(a["status"] == "To Do" for a in agents)
st.html(f'''<div class="portfolio-summary" aria-label="Portfolio summary">
    <span><strong>{len(agents)}</strong> agents in the portfolio</span>
    <span><strong>{built_count}</strong> built</span>
    <span><strong>{progress_count}</strong> in progress</span>
    <span><strong>{planned_count}</strong> planned</span>
</div>''')

with st.container(key="catalogue_filters"):
    search_col, category_col, status_col = st.columns([2, 1, 1])
    with search_col:
        query = st.text_input("Search agents", placeholder="Search by name or capability", key="search")
    with category_col:
        category = st.selectbox("Category", ["All categories"] + sorted({a["category"] for a in agents}), key="category")
    with status_col:
        status = st.selectbox("Build status", ["All statuses", "Built", "In progress", "Planned"], key="status")

terms = query.casefold().split()
filtered = [a for a in agents
            if (category == "All categories" or a["category"] == category)
            and (status == "All statuses" or STATUS_LABELS.get(a["status"]) == status)
            and all(term in f'{a["name"]} {a["category"]} {a["description"]}'.casefold() for term in terms)]
st.caption(f"Showing {len(filtered)} of {len(agents)} agents · Select a tile to explore")

if not filtered:
    st.info("No agents match your search. Try another term or change the filters.")
else:
    with st.container(key="agent_grid"):
        for start in range(0, len(filtered), 4):
            columns = st.columns(4)
            for column, agent in zip(columns, filtered[start:start + 4]):
                with column, st.container(key=f'agent_card_{agent["id"]}'):
                    status_class = STATUS_CLASSES.get(agent["status"], "planned")
                    label = STATUS_LABELS.get(agent["status"], agent["status"])
                    st.html(f'''<article class="agent-card" aria-hidden="true">
                        <div class="card-top"><span class="agent-icon">{icon_svg(agent["icon"])}</span>
                        <span class="status-badge {status_class}">{escape(label)}</span></div>
                        <h3>{escape(agent["name"])}</h3>
                        <p>{escape(agent["category"])}</p>
                        <span class="card-action">Explore agent</span>
                    </article>''')
                    if st.button(f'Explore {agent["name"]}', key=agent["id"], use_container_width=True):
                        show_agent(agent)

st.html('<footer class="showcase-footer"><strong>MarketCloud</strong><span>AI Agent Showcase · Built for better possibilities.</span></footer>')
