import io
import json
import unittest
from unittest.mock import patch
from shell import service


class ServiceTests(unittest.TestCase):
    @patch("shell.service.subprocess.run")
    def test_controls(self, run):
        for name, command in service.ACTIONS.items():
            service.handle(name)
            run.assert_called_with(command, check=True, timeout=4, capture_output=True)
        self.assertIn("1.0", service.ACTIONS["louder"])
        service.handle("mute; exit")
        self.assertEqual(run.call_count, 5)
        run.side_effect = FileNotFoundError()
        self.assertIn("권한", service.handle("mute"))

    @patch("shell.service.http.client.HTTPConnection")
    def test_payload(self, connect):
        response = connect.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"response":"<b>hello</b>"}'
        question = "안녕 $(echo test)"
        self.assertEqual(service.ask(question), "<b>hello</b>")
        connect.assert_called_once_with("127.0.0.1", 11434, timeout=60)
        method, endpoint, body, headers = connect.return_value.request.call_args.args
        self.assertEqual((method, endpoint), ("POST", "/api/generate"))
        self.assertEqual(set(json.loads(body)), {"model", "prompt", "stream", "think", "system", "format"})
        self.assertEqual(json.loads(body)["prompt"], question)
        for action, expected in [("mute", "mute"), ("sh", ""), ([], "")]:
            data = json.dumps({"answer": "ok", "action": action})
            response.read.return_value = json.dumps({"response": data}).encode()
            self.assertEqual(service.ask("test")["action"], expected)
        response.status = 302
        self.assertIn("모델", service.ask("test"))

    @patch("shell.service.http.client.HTTPConnection", side_effect=TimeoutError)
    def test_failure(self, connect):
        for phrase in [" ", "a" * 2001]:
            self.assertIn("2000", service.ask(phrase))
        connect.assert_not_called()
        with patch("sys.stdin", io.StringIO("test\n")):
            self.assertIn("Ollama", service.handle("ask"))
