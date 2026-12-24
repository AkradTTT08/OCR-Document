"""A model name from .env must reach Google clean: newer google-genai versions refuse spaces, # and the like."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'backend'))
import gemini_utils as g

DEFAULT = g.FORCED_MODEL_DEFAULT


class ModelName(unittest.TestCase):
    def forced(self, value):
        with mock.patch.dict(os.environ, {'GEMINI_FORCE_MODEL': value}):
            return g.forced_model()

    def test_forced_model(self):
        for value in ('gemini-2.5-flash', ' gemini-2.5-flash\r', '"gemini-2.5-flash"', "'gemini-2.5-flash' # cheap",
                      'gemini-2.5-flash # cheap', 'gemini-2.5-flash#cheap', 'gemini-2.5-flash gemini-2.5-pro'):
            self.assertEqual(self.forced(value), 'gemini-2.5-flash', value)
        for value in ('', '   ', '# comment', 'Gemini 2.5 Flash', '{model}', '"', '""'):
            self.assertEqual(self.forced(value), DEFAULT, value)
        for value in ('off', 'OFF', '"off"', 'off # per agent'):
            self.assertEqual(self.forced(value), '', value)

    def test_per_agent_model_when_the_guard_is_off(self):
        with mock.patch.dict(os.environ, {'GEMINI_FORCE_MODEL': 'off', 'GEMINI_MODEL': 'gemini-2.5-pro # best'}):
            self.assertEqual(g.resolve_configured_model('GEMINI_MODEL'), 'gemini-2.5-pro')
            self.assertEqual(g.build_fallback_models()[0], 'gemini-2.5-pro')
        with mock.patch.dict(os.environ, {'GEMINI_FORCE_MODEL': 'off', 'GEMINI_MODEL': 'my model'}):
            self.assertEqual(g.resolve_configured_model('GEMINI_MODEL'), DEFAULT)

    def test_direct_requests_are_cleaned_too(self):
        with mock.patch.dict(os.environ, {'GEMINI_FORCE_MODEL': 'gemini-2.5-flash # cheap'}):
            self.assertEqual(g.enforce_model('anything # else'), 'gemini-2.5-flash')


if __name__ == '__main__':
    unittest.main()
