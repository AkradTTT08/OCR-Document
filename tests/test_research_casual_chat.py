"""QA Research: everyday conversation with Dr. Methawee, apart from project answers."""
import base64
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

from flask import Flask

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from orchestrator.agents import METHAWEE_VOICE, QAResearchAgent, split_casual_reply, thai_datetime_label  # noqa: E402
from orchestrator.state import QAState  # noqa: E402
from routes.research_requirements import bp as research_bp  # noqa: E402

PROJECT_ID = "11111111-1111-1111-1111-111111111111"


class SplitCasualReply(unittest.TestCase):
    def split(self, *chunks):
        casual, rest = split_casual_reply(chunks)
        return casual, "".join(rest)

    def test_marker_is_removed_however_it_is_chunked(self):
        for chunks in (["[[CHAT]] สวัสดีค่ะ"], ["[[", "CHAT", "]]", "\n", "สวัสดี", "ค่ะ"], ["\n[[CHAT]]\nสวัสดีค่ะ"]):
            self.assertEqual(self.split(*chunks), (True, "สวัสดีค่ะ"))

    def test_project_reply_is_untouched(self):
        for chunks in (["### สรุป\n", "- a [[CHAT]]"], ["[", "การ์ด: TRL-1] x"], ["ok"], []):
            self.assertEqual(self.split(*chunks), (False, "".join(chunks)))

    def test_project_reply_still_streams(self):
        def endless():
            while True:
                yield "x"
        casual, rest = split_casual_reply(endless())
        self.assertEqual((casual, next(rest)), (False, "x"))


class CasualPrompt(unittest.TestCase):
    def test_date_label(self):
        self.assertEqual(thai_datetime_label(datetime(2026, 12, 25, 9, 5)),
                         "วันศุกร์ที่ 25 ธันวาคม พ.ศ. 2569 (ค.ศ. 2026) เวลา 09:05 น. ตามเวลาประเทศไทย")

    def test_prompt_knows_today_and_stays_honest_about_being_an_ai(self):
        with patch("orchestrator.agents.get_bangkok_now", return_value=datetime(2026, 12, 25, 9, 5)):
            system, _ = QAResearchAgent._build_prompt_and_system(QAState(project_id="p", instruction="q"))
            casual, prompt = QAResearchAgent._build_casual_prompt_and_system(
                QAState(project_id="p", instruction="q", kb_context="SECRET-KB"))
        self.assertIn("วันศุกร์ที่ 25 ธันวาคม", system)
        self.assertIn("วันศุกร์ที่ 25 ธันวาคม", casual)
        self.assertIn("ว่าเป็น AI", casual)
        self.assertNotIn("SECRET-KB", casual + prompt)

    def test_she_has_the_same_voice_in_both_prompts(self):
        state = QAState(project_id="p", instruction="q")
        for build in (QAResearchAgent._build_prompt_and_system, QAResearchAgent._build_casual_prompt_and_system):
            system, _ = build(state)
            self.assertEqual(system.count(METHAWEE_VOICE), 1)

    def test_project_answers_think_first_and_small_talk_does_not(self):
        client = MagicMock()
        client.models.generate_content_stream.side_effect = lambda **_: iter([MagicMock(text="ok", usage_metadata=None)])
        with patch("ocr_engine.get_all_api_keys", return_value=["k"]), \
                patch("ocr_engine._get_gemini_client", return_value=client), \
                patch("orchestrator.agents.build_fallback_models", return_value=["gemini-3.1-flash-lite"]):
            for casual in (False, True):
                list(QAResearchAgent.generate_stream(QAState(project_id="p", instruction="q"), casual=casual))
        project, chat = [c.kwargs["config"].thinking_config
                         for c in client.models.generate_content_stream.call_args_list]
        self.assertEqual(project.thinking_level.value, "MEDIUM")
        self.assertIsNone(chat)


class CasualRoute(unittest.TestCase):
    def chat(self, reply, chat_reply=()):
        app = Flask(__name__)
        app.register_blueprint(research_bp)
        kb = {"context_str": "ctx", "sources_metadata": [{"type": "document", "name": "SRS.pdf"}]}
        user = {"username": "tester", "role": "user", "allowed_projects": ["all"]}
        with patch("core.auth.resolve_request_auth", return_value=user), \
                patch("research_agents.build_agent_work", return_value={}), \
                patch("db_ingestion.retrieve_comprehensive_qa_context", return_value=kb), \
                patch("orchestrator.agents.QAResearchAgent.generate_stream", side_effect=lambda s, casual=False: iter(chat_reply if casual else reply)):
            res = app.test_client().post("/api/research/chat", json={"project_id": PROJECT_ID, "message": "q"})
            body = res.get_data(as_text=True)
        self.assertEqual(res.status_code, 200, body)
        return body, json.loads(base64.b64decode(res.headers["X-Research-Sources"]))

    def test_casual_reply_lists_no_sources(self):
        body, sources = self.chat(["[[CHAT]]"], ["วันนี้", "วันศุกร์ค่ะ"])
        self.assertEqual(body, "วันนี้วันศุกร์ค่ะ")
        self.assertTrue(sources["casual"])
        self.assertEqual(sources["sources"], [])

    def test_project_reply_keeps_its_sources(self):
        body, sources = self.chat(["ตามเอกสาร", " ..."])
        self.assertEqual(body, "ตามเอกสาร ...")
        self.assertNotIn("casual", sources)
        self.assertEqual(sources["sources"][0]["name"], "SRS.pdf")


if __name__ == "__main__":
    unittest.main()
