"""Tests for QA Board Cards as a knowledge source in QA Research."""
import base64
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from flask import Flask

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import research_board_cards as rbc  # noqa: E402
from routes.research_requirements import bp as research_bp  # noqa: E402

PROJECT_ID = "11111111-1111-1111-1111-111111111111"
CARD_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
CARD_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


def _row(card_id, ext, title, status="todo", **extra):
    row = {
        "card_id": card_id,
        "ext_card_id": ext,
        "title": title,
        "description": f"Description of {title}",
        "status": status,
        "card_type": "Bug",
        "priority": "High",
        "story_points": "3",
        "labels_json": json.dumps([{"name": "Login"}]),
        "members_json": json.dumps([{"name": "Somchai"}]),
        "actions_json": json.dumps([{"user_name": "Malee", "date": "2026-12-01", "text": "Reproduced on Chrome"}]),
        "analyzed_test_cases_json": json.dumps({"test_cases": [
            {"tc_id": "TC-007", "title": "Login with locked account", "priority": "High",
             "category": "Negative", "expected_result": "Show account locked message"},
        ]}),
        "test_result": None,
    }
    row.update(extra)
    return row


class FakeCursor:
    """Answers the two queries load_project_cards makes."""

    def __init__(self, rows, columns=None):
        self.rows = rows
        self.columns = columns
        self.calls = []
        self._result = None
        self.connection = MagicMock()

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        if "board_integrations" in sql:
            self._result = [(json.dumps(self.columns),)] if self.columns else []
        else:
            self._result = [(r,) for r in self.rows]

    def fetchone(self):
        return self._result[0] if self._result else None

    def fetchall(self):
        return self._result

    def close(self):
        pass


class CardContextTests(unittest.TestCase):
    def test_row_to_card_parses_json_fields_and_column_title(self):
        card = rbc.row_to_card(_row(CARD_A, "TRL-12", "Login fails"), {"todo": "Backlog"})
        self.assertEqual(card["column"], "Backlog")
        self.assertEqual(card["members"][0]["name"], "Somchai")
        self.assertEqual(card["comments"][0]["text"], "Reproduced on Chrome")
        self.assertEqual(card["test_cases"][0]["tc_id"], "TC-007")

    def test_row_to_card_tolerates_bad_json(self):
        card = rbc.row_to_card(_row(CARD_A, "", "X", labels_json="not json", actions_json=None,
                                    analyzed_test_cases_json="[1,2]"))
        self.assertEqual(card["labels"], [])
        self.assertEqual(card["comments"], [])
        self.assertEqual(card["test_cases"], [])
        self.assertEqual(rbc.card_ref(card), CARD_A[:8])

    def test_context_contains_card_content_and_citation_label(self):
        card = rbc.row_to_card(_row(CARD_A, "TRL-12", "Login fails", status="in_progress"))
        ctx = rbc.build_cards_context([card])
        text = ctx["context_str"]
        for expected in ("[การ์ด: TRL-12] Login fails", "In Progress", "Somchai",
                         "Reproduced on Chrome", "TC-007", "Show account locked message",
                         "Description of Login fails"):
            self.assertIn(expected, text)
        self.assertEqual(ctx["cards_count"], 1)
        self.assertEqual(ctx["sources"][0]["type"], "board_card")
        self.assertEqual(ctx["sources"][0]["ref"], "TRL-12")

    def _big_board(self, n):
        return [rbc.row_to_card(_row(f"{i:08d}-0000-0000-0000-000000000000", f"C-{i}", f"Card {i}",
                                     description="x" * 4000)) for i in range(n)]

    def test_large_board_gets_relevant_detail_plus_index_of_all(self):
        cards = self._big_board(40)
        cards[33]["title"] = "Payment refund timeout"
        ctx = rbc.build_cards_context(cards, all_cards=True, query="refund timeout ล้มเหลว")
        text = ctx["context_str"]
        self.assertLessEqual(len(text), rbc.DETAIL_BUDGET + rbc.INDEX_BUDGET + 2000)
        self.assertEqual(ctx["truncated"], 0)
        self.assertEqual(ctx["cards_count"], 40)
        self.assertLess(ctx["detailed_count"], 40)
        # the most relevant card is first and in full detail; every card is at least indexed
        self.assertEqual(ctx["sources"][0]["ref"], "C-33")
        self.assertIn("#### [การ์ด: C-33] Payment refund timeout", text)
        for i in range(40):
            self.assertIn(f"[การ์ด: C-{i}]", text)
        self.assertEqual(len({s["ref"] for s in ctx["sources"]}), 40)

    def test_index_is_capped_when_board_is_huge(self):
        ctx = rbc.build_cards_context(self._big_board(1500), all_cards=True)
        self.assertGreater(ctx["truncated"], 0)
        self.assertEqual(ctx["cards_count"] + ctx["truncated"], 1500)
        self.assertEqual(len(ctx["sources"]), ctx["cards_count"])

    def test_empty_cards_give_empty_context(self):
        self.assertEqual(rbc.build_cards_context([])["context_str"], "")

    def test_normalize_card_ids(self):
        self.assertEqual(rbc.normalize_card_ids([" a ", "a", "", None, "b"]), ["a", "b"])
        self.assertEqual(rbc.normalize_card_ids("a"), ["a"])
        self.assertEqual(rbc.normalize_card_ids({"x": 1}), [])
        self.assertEqual(rbc.normalize_card_ids(None), [])

    def test_load_scopes_query_to_project_and_selected_ids(self):
        cur = FakeCursor([_row(CARD_A, "TRL-12", "Login fails")])
        cards = rbc.load_project_cards(cur, PROJECT_ID, [CARD_A])
        sql, params = cur.calls[-1]
        self.assertIn("project_id = %s::uuid", sql)
        self.assertIn("ANY(%s)", sql)
        self.assertEqual(params[0], PROJECT_ID)
        self.assertEqual(params[1], [CARD_A])
        self.assertEqual(len(cards), 1)

    def test_load_all_skips_header_cards(self):
        cur = FakeCursor(
            [_row(CARD_A, "TRL-12", "Login fails"), _row(CARD_B, "", "Done")],
            columns=[{"id": "todo", "title": "To Do"}],
        )
        cards = rbc.load_project_cards(cur, PROJECT_ID)
        self.assertEqual([c["title"] for c in cards], ["Login fails"])
        self.assertNotIn("ANY(%s)", cur.calls[-1][0])

    def test_load_returns_empty_on_db_error(self):
        cur = MagicMock()
        cur.execute.side_effect = Exception("relation board_cards does not exist")
        self.assertEqual(rbc.load_project_cards(cur, PROJECT_ID), [])


LIVE_COLUMNS = {"list-1": "Sprint Doing"}


def _live(raw_id, ext, title, saved_id=None, **extra):
    card = {
        "id": saved_id or raw_id, "saved_id": saved_id, "raw_ext_id": raw_id, "ext_card_id": ext,
        "title": title, "description": "live desc", "status": "list-1", "type": "Bug",
        "priority": "High", "labels": [], "members": [{"name": "Live Dev"}],
        "actions": [{"user_name": "PO", "date": "2026-12-20", "text": "Fresh live comment"}],
        "story_points": "2", "test_result": None,
    }
    card.update(extra)
    return card


class LiveMergeTests(unittest.TestCase):
    def setUp(self):
        rbc._live_cache.clear()

    def _load(self, live_cards, saved_rows, card_ids=None):
        cur = FakeCursor(saved_rows)
        with patch.object(rbc, "_fetch_live_board", return_value=(live_cards, LIVE_COLUMNS, "")):
            return rbc.load_research_cards(cur, PROJECT_ID, card_ids)[0]

    def test_live_card_merges_saved_test_cases(self):
        cards = self._load(
            [_live("trello-raw-1", "TRL-12", "Login fails (renamed)")],
            [_row(CARD_A, "TRL-12", "Login fails", raw_ext_id="trello-raw-1")],
        )
        self.assertEqual(len(cards), 1)
        c = cards[0]
        self.assertEqual(c["card_id"], CARD_A)
        self.assertEqual(c["title"], "Login fails (renamed)")
        self.assertEqual(c["column"], "Sprint Doing")
        self.assertEqual(c["members"][0]["name"], "Live Dev")
        self.assertEqual(c["comments"][0]["text"], "Fresh live comment")
        self.assertEqual(c["test_cases"][0]["tc_id"], "TC-007")

    def test_unsaved_live_cards_and_offboard_saved_cards_are_both_kept(self):
        cards = self._load(
            [_live("trello-raw-2", "TRL-13", "Checkout bug")],
            [_row(CARD_A, "TRL-12", "Login fails")],
        )
        self.assertEqual(sorted(c["title"] for c in cards), ["Checkout bug", "Login fails"])
        live = next(c for c in cards if c["title"] == "Checkout bug")
        self.assertEqual(live["card_id"], "trello-raw-2")

    def test_selection_matches_live_raw_id_or_saved_id(self):
        live = [_live("trello-raw-2", "TRL-13", "Checkout bug"), _live("trello-raw-3", "TRL-14", "Other")]
        saved = [_row(CARD_A, "TRL-12", "Login fails")]
        cards = self._load(live, saved, card_ids=["trello-raw-2", CARD_A])
        self.assertEqual(sorted(c["title"] for c in cards), ["Checkout bug", "Login fails"])

    def test_live_fetch_is_cached_per_project(self):
        cur = FakeCursor([])
        fake = MagicMock(return_value=(True, [_live("r1", "TRL-1", "A")], [{"id": "list-1", "title": "Doing"}], "", "trello"))
        with patch("routes.board_cards.fetch_live_board_data", fake):
            rbc.load_research_cards(cur, PROJECT_ID)
            cards, err = rbc.load_research_cards(cur, PROJECT_ID)
        self.assertEqual(fake.call_count, 1)
        self.assertEqual(cards[0]["column"], "Doing")
        self.assertEqual(err, "")

    def test_live_error_is_reported_and_saved_cards_still_returned(self):
        cur = FakeCursor([_row(CARD_A, "TRL-12", "Login fails")])
        fake = MagicMock(return_value=(False, [], [], "not connected", None))
        with patch("routes.board_cards.fetch_live_board_data", fake):
            cards, err = rbc.load_research_cards(cur, PROJECT_ID)
        self.assertEqual(err, "not connected")
        self.assertEqual([c["title"] for c in cards], ["Login fails"])


class ResearchRouteTests(unittest.TestCase):
    def setUp(self):
        rbc._live_cache.clear()
        app = Flask(__name__)
        app.register_blueprint(research_bp)
        self.client = app.test_client()
        self.cursor = FakeCursor([_row(CARD_A, "TRL-12", "Login fails")])
        conn = MagicMock()
        conn.cursor.return_value = self.cursor
        self.conn_patch = patch("db_ingestion.get_db_connection", return_value=conn)
        self.conn_patch.start()

    def tearDown(self):
        self.conn_patch.stop()

    def test_board_cards_listing(self):
        res = self.client.get(f"/api/research/board-cards?project_id={PROJECT_ID}")
        self.assertEqual(res.status_code, 200)
        card = res.get_json()["cards"][0]
        self.assertEqual(card["ref"], "TRL-12")
        self.assertEqual(card["assignees"], ["Somchai"])
        self.assertEqual(card["comments_count"], 1)
        self.assertEqual(card["test_cases_count"], 1)

    def test_board_cards_listing_rejects_bad_project(self):
        res = self.client.get("/api/research/board-cards?project_id=not-a-uuid")
        self.assertEqual(res.status_code, 400)

    def _chat(self, payload, projects=("all",)):
        captured = {}

        def fake_stream(state):
            captured["kb"] = state.kb_context
            yield "ok"

        kb = {"context_str": "### DOC CONTEXT", "project_name": "P", "project_code": "69E",
              "sources_metadata": [{"type": "document", "name": "SRS.pdf", "category": "SRS"}]}
        user = {"username": "tester", "role": "user", "allowed_projects": list(projects)}
        with patch("core.auth.resolve_request_auth", return_value=user), \
                patch("research_agents.build_agent_work", return_value={}), \
                patch("db_ingestion.retrieve_comprehensive_qa_context", return_value=kb), \
                patch("orchestrator.agents.QAResearchAgent.generate_stream", side_effect=fake_stream):
            res = self.client.post("/api/research/chat", json=payload)
            body = res.get_data(as_text=True)
        if res.status_code != 200:
            return res, body, None, captured
        sources = json.loads(base64.b64decode(res.headers["X-Research-Sources"]).decode("utf-8"))
        return res, body, sources, captured

    def test_chat_includes_selected_cards_with_documents(self):
        res, body, sources, captured = self._chat({
            "project_id": PROJECT_ID, "message": "สรุปการ์ดนี้", "card_ids": [CARD_A],
        })
        self.assertEqual(res.status_code, 200)
        self.assertEqual(body, "ok")
        self.assertIn("[การ์ด: TRL-12] Login fails", captured["kb"])
        self.assertIn("### DOC CONTEXT", captured["kb"])
        self.assertEqual(sources["cards_count"], 1)
        self.assertEqual([s["type"] for s in sources["sources"]], ["board_card", "document"])

    def test_chat_all_cards_does_not_filter_by_id(self):
        _, _, sources, captured = self._chat({
            "project_id": PROJECT_ID, "message": "q", "include_all_cards": True,
        })
        self.assertIn("all cards in project", captured["kb"])
        self.assertNotIn("ANY(%s)", self.cursor.calls[-1][0])
        self.assertEqual(sources["cards_count"], 1)

    def test_chat_refuses_a_project_the_user_cannot_open(self):
        res, _, _, captured = self._chat({"project_id": PROJECT_ID, "message": "q"},
                                         projects=["99999999-9999-9999-9999-999999999999"])
        self.assertEqual(res.status_code, 403)
        self.assertEqual(captured, {})

    def test_chat_without_cards_is_unchanged(self):
        _, _, sources, captured = self._chat({"project_id": PROJECT_ID, "message": "q"})
        self.assertEqual(captured["kb"], "### DOC CONTEXT")
        self.assertEqual(sources["cards_count"], 0)
        self.assertEqual(self.cursor.calls, [])


if __name__ == "__main__":
    unittest.main()
