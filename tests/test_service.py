import io
import json
import unittest
from unittest.mock import patch, ANY
from shell import service


class ServiceTests(unittest.TestCase):
    @patch("shell.service.subprocess.run")
    def test_controls(self, run):
        for name, command in service.ACTIONS.items():
            service.handle(name)
            run.assert_called_with(command, check=True, timeout=4, capture_output=True, env=ANY)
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
        self.assertEqual(set(json.loads(body)), {"model", "prompt", "stream", "think", "system", "format", "options"})
        self.assertEqual(json.loads(body)["prompt"], question)
        for action, expected in [("mute", "mute"), ("sh", ""), ([], "")]:
            data = json.dumps({"answer": "ok", "action": action})
            response.read.return_value = json.dumps({"response": data}).encode()
            result = service.ask("test")
            if expected:
                self.assertEqual(result["action"], expected)
                self.assertIn("승인", result["answer"])
            else:
                self.assertEqual(result, "ok")
        response.status = 302
        self.assertIn("모델", service.ask("test"))

    @patch("shell.service.http.client.HTTPConnection", side_effect=TimeoutError)
    def test_failure(self, connect):
        for phrase in [" ", "a" * 2001]:
            self.assertIn("2000", service.ask(phrase))
        connect.assert_not_called()
        with patch("sys.stdin", io.StringIO("test\n")):
            self.assertIn("Ollama", service.handle("ask"))

    @patch("shell.service.read_control")
    def test_partial_status(self, read):
        read.side_effect = ["Volume: 0.50 [MUTED]", FileNotFoundError()]
        self.assertEqual(service.levels(), "음량 50% (음소거)   ·   밝기 —")
        read.side_effect = [TimeoutError(), "panel,backlight,10,5%,200"]
        self.assertEqual(service.levels(), "음량 —   ·   밝기 5%")

    @patch("shell.service.read_control")
    def test_session_limits(self, read):
        for action, value, target in [("dimmer", 3, "1"), ("brighter", 99, "100")]:
            read.side_effect = [f"panel,backlight,{value},0%,100", ""]
            service.session_brightness(action)
            self.assertEqual(read.call_args.args[-3:], ("backlight", "panel", target))

    @patch.dict("os.environ", YUUN_MODEL="test")
    @patch("shell.service.http.client.HTTPConnection")
    def test_status(self, connect):
        response = connect.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"models":[{"name":"test:latest"}]}'
        self.assertEqual(service.model_status(), "모델 준비됨")
        connect.return_value.request.assert_called_once_with("GET", "/api/tags")
        response.read.return_value = b'{"models":[]}'
        self.assertEqual(service.model_status(), "모델 미설치")
        response.read.side_effect = TimeoutError
        self.assertEqual(service.model_status(), "서버 미연결")

    @patch("shell.service.session_brightness")
    @patch("shell.service.subprocess.run")
    def test_permission_fallback(self, run, fallback):
        run.side_effect = service.subprocess.CalledProcessError(
            1, "brightnessctl", stderr=b"Permission denied"
        )
        service.handle("dimmer")
        fallback.assert_called_once_with("dimmer")
        fallback.reset_mock()
        service.handle("mute")
        run.side_effect = service.subprocess.TimeoutExpired("brightnessctl", 4)
        service.handle("brighter")
        fallback.assert_not_called()
