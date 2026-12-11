"""One-Click pipeline background job: step status, saved Phase 2 report reuse, failure reporting."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from routes import automation_agents as aa  # noqa: E402

PID = '11111111-1111-1111-1111-111111111111'


def _params(**kw):
    base = {'project_id': PID, 'url': '', 'username': '', 'password': '', 'play_instructions': '',
            'browser_type': 'chromium', 'rerun_alignment': False}
    base.update(kw)
    return base


class PipelineJobTests(unittest.TestCase):
    def setUp(self):
        aa._PIPELINE_JOBS.clear()
        self.cases = [{'tc_id': 'TC-1', 'selected': True}, {'tc_id': 'TC-2', 'selected': False}]
        self.gen_calls = []

        def fake_gen(**kw):
            self.gen_calls.append(kw)
            kw['on_progress'](1, 2, 'Menu A')
            kw['on_progress'](2, 2, 'Menu B')
            return True, {'suites': [], 'message': 'สร้าง test ได้ 1/1 ข้อ'}

        self.patches = [
            mock.patch('agent_playwright_automation.get_or_extract_project_test_cases',
                       return_value=(True, {'test_cases': self.cases})),
            mock.patch('agent_playwright_automation.synthesize_smart_test_data',
                       return_value=(True, {'test_cases': self.cases, 'filled': 0, 'kept': 2})),
            mock.patch('agent_playwright_automation.generate_accurate_playwright_scripts', side_effect=fake_gen),
            mock.patch('agent_playwright_automation.playwright_mcp_interactive_play'),
            mock.patch('agent_3_alignment.run_alignment_analysis'),
            mock.patch('agent_3_alignment.get_saved_alignment_report',
                       return_value={'coverage': {}, 'updated_at': '2026-12-11T07:00:00'}),
        ]
        self.mocks = [p.start() for p in self.patches]
        self.play, self.run_align = self.mocks[3], self.mocks[4]

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def _steps(self, job):
        return {s['key']: s for s in job['steps']}

    def test_saved_report_is_reused_and_only_selected_cases_go_to_scripts(self):
        job = aa._pipeline_new_job(PID, 'u')
        aa._run_pipeline_job(job, _params())
        st = self._steps(job)
        self.assertEqual(job['status'], 'done')
        self.assertEqual(st['web_play']['status'], 'skipped')
        self.assertIn('ไม่ได้เปลี่ยน', st['test_data']['detail'])
        self.assertEqual(st['alignment']['status'], 'skipped')
        self.run_align.assert_not_called()
        self.assertEqual(st['scripts']['status'], 'done')
        self.assertEqual([c['tc_id'] for c in self.gen_calls[0]['selected_test_cases']], ['TC-1'])
        self.assertIsNone(job['progress'])
        self.assertIn('test_script', aa._pipeline_public(job)['result'])

    def test_rerun_alignment_calls_phase2(self):
        self.run_align.return_value = (True, {'coverage': {'totals': {'covered': 5, 'requirements': 8}}})
        job = aa._pipeline_new_job(PID, 'u')
        aa._run_pipeline_job(job, _params(rerun_alignment=True))
        self.run_align.assert_called_once()
        self.assertIn('5/8', self._steps(job)['alignment']['detail'])

    def test_web_play_reports_login_only(self):
        self.play.return_value = (True, {'web_state': {'title': 'Login', 'interactive_elements': [{'type': 'password'}],
                                                        'recorded_actions': [1, 2]}, 'file_saved': 'f.json'})
        job = aa._pipeline_new_job(PID, 'u')
        aa._run_pipeline_job(job, _params(url='https://staging.example.com'))
        self.assertIn('หน้า Login', self._steps(job)['web_play']['detail'])
        self.assertEqual(self.gen_calls[0]['mode'], 'hybrid')

    def test_script_failure_marks_job_failed(self):
        self.mocks[2].side_effect = None
        self.mocks[2].return_value = (False, 'AI ไม่ตอบ')
        job = aa._pipeline_new_job(PID, 'u')
        aa._run_pipeline_job(job, _params())
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(self._steps(job)['scripts']['status'], 'failed')
        self.assertIn('AI ไม่ตอบ', job['error'])
        self.assertNotIn('result', aa._pipeline_public(job))

    def test_progress_is_recorded(self):
        seen = []
        orig = self.mocks[2].side_effect

        def gen(**kw):
            r = orig(**kw)
            seen.append(dict(job['progress']))
            return r
        self.mocks[2].side_effect = gen
        job = aa._pipeline_new_job(PID, 'u')
        aa._run_pipeline_job(job, _params())
        self.assertEqual(seen[0], {'done': 2, 'total': 2, 'label': 'เมนู Menu B'})


if __name__ == '__main__':
    unittest.main()
