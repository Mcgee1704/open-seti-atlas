import unittest
from unittest.mock import patch

from atlas.local_ai import LocalAI


class LocalConnectorTest(unittest.TestCase):
    def test_network_origin_is_local_only(self):
        for origin in ("https://example.com:443", "http://192.168.1.2:1234", "http://127.0.0.1:1234/api"):
            with self.assertRaises(ValueError):
                LocalAI("openai-compatible", origin)

    def test_openai_protocol_uses_a_structured_response(self):
        connector = LocalAI("openai-compatible", "http://localhost:1234")
        schema = {"type": "object"}
        with patch.object(connector, "request", return_value={"choices": [{"message": {"content": "{}"}}]}) as request:
            self.assertEqual(connector.chat("local", [], schema), "{}")
        self.assertEqual(request.call_args.args[0], "/v1/chat/completions")
        self.assertEqual(request.call_args.args[1]["response_format"]["json_schema"]["schema"], schema)
