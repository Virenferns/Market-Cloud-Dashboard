import json
import os
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree as ET

os.environ["MARKETCLOUD_SHEET_URL"] = ""  # tests never touch the network

import streamlit as st  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

import catalogue  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
AGENTS = json.loads((ROOT / "data/agents.json").read_text())

SAMPLE_SHEET = (
    "Agent Name,Description,Built  By,Status,Video Links,AWS Hosted URL\n"
    "Clinical Trials Agent,Trial answers.,Azeem,done,"
    "\"https://youtu.be/a1\nhttps://youtu.be/a2\",https://agent.example.com\n"
    "Brand New Agent,,Sam,In progress,javascript:alert(1),http://insecure.example.com\n"
    ",,,,,\n"
    "Brand New Agent,Duplicate name,Sam,To Do,,\n"
)


class SheetParsingTests(unittest.TestCase):
    def test_parses_columns_links_and_statuses(self):
        clinical, new, duplicate = catalogue.parse_sheet(SAMPLE_SHEET)
        self.assertEqual(clinical["status"], "Done")
        self.assertEqual(clinical["video_links"], ["https://youtu.be/a1", "https://youtu.be/a2"])
        self.assertEqual(clinical["url"], "https://agent.example.com")
        self.assertEqual((clinical["category"], clinical["icon"]), ("Healthcare", "flask-conical"))
        # Unsafe or non-https links are dropped; unknown agents get the default look.
        self.assertEqual(new["video_links"], [])
        self.assertIsNone(new["url"])
        self.assertEqual(new["status"], "In Progress")
        self.assertEqual((new["category"], new["icon"]), catalogue.DEFAULT_PRESENTATION)
        self.assertNotEqual(new["id"], duplicate["id"])

    def test_rejects_sheet_without_name_column(self):
        with self.assertRaises(catalogue.SheetError):
            catalogue.parse_sheet("Name,Description\nX,Y\n")

    def test_falls_back_to_saved_copy_when_sheet_unreachable(self):
        with mock.patch.object(catalogue, "SHEET_CSV_URL", "https://example.invalid"), \
                mock.patch.object(catalogue, "fetch_sheet", side_effect=catalogue.SheetError("down")):
            agents, live = catalogue.load_agents()
        self.assertFalse(live)
        self.assertEqual(agents, AGENTS)


class ShowcaseTests(unittest.TestCase):
    def app(self):
        st.cache_data.clear()  # the app caches the catalogue between runs
        app = AppTest.from_file(str(ROOT / "app.py")).run()
        self.assertFalse(app.exception)
        return app

    def tile_keys(self, app):
        return [b.key for b in app.button if b.key != "refresh_sheet"]

    def test_catalogue_and_icons(self):
        self.assertEqual(len({a["id"] for a in AGENTS}), len(AGENTS))
        self.assertEqual(self.tile_keys(self.app()), [a["id"] for a in AGENTS])
        for agent in AGENTS:
            icon = ET.parse(ROOT / "assets/icons" / f'{agent["icon"]}.svg').getroot()
            self.assertTrue(icon.tag.endswith("svg"))

    def test_every_agent_opens_its_own_dialog(self):
        for agent in AGENTS:
            with self.subTest(agent=agent["name"]):
                app = self.app()
                app.button(key=agent["id"]).click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.subheader[0].value, agent["name"])
                info = [i.value for i in app.info]
                self.assertEqual("Agent access link coming soon." in info, not agent["url"])
                self.assertEqual("Demo video coming soon." in info, not agent["video_links"])

    def test_dialog_shows_links_when_present(self):
        agent = dict(AGENTS[0], url="https://agent.example.com", video_links=["https://youtu.be/a1"])
        with mock.patch.object(catalogue, "load_saved", return_value=[agent]):
            app = self.app()
            app.button(key=agent["id"]).click().run()
        info = [i.value for i in app.info]
        self.assertNotIn("Agent access link coming soon.", info)
        self.assertNotIn("Demo video coming soon.", info)

    def captions(self, app):
        return " ".join(c.value for c in app.caption)

    def test_refresh_button_picks_up_sheet_changes(self):
        renamed = [dict(AGENTS[0], name="Renamed Agent")]
        with mock.patch.object(catalogue, "load_agents", return_value=(AGENTS, True)) as load:
            app = self.app()
            self.assertIn("Last updated", self.captions(app))
            load.return_value = (renamed, True)
            app.button(key="refresh_sheet").click().run()
        self.assertFalse(app.exception)
        self.assertEqual([b.label for b in app.button if b.key == renamed[0]["id"]], ["Explore Renamed Agent"])
        self.assertEqual(len(self.tile_keys(app)), 1)

    def test_says_when_showing_the_saved_copy(self):
        self.assertIn("showing the last saved copy", self.captions(self.app()))

    def test_filters_and_empty_results(self):
        app = self.app()
        app.text_input(key="search").set_value("  CLINICAL trial  ").run()
        self.assertEqual(self.tile_keys(app), ["clinical-trials-agent"])
        app.text_input(key="search").set_value("").run()
        app.selectbox(key="category").select("Healthcare").run()
        self.assertEqual(self.tile_keys(app), ["clinical-trials-agent"])
        app.text_input(key="search").set_value("no-such-agent-xyz").run()
        self.assertEqual(self.tile_keys(app), [])
        self.assertIn("No agents match", app.info[0].value)


if __name__ == "__main__":
    unittest.main()
