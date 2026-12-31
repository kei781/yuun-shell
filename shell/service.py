"""One request per process. Never interpret input as code."""
import http.client
import json
import os
import subprocess
import sys

ACTIONS = {
    "louder": ["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "5%+"],
    "softer": ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"],
    "mute": ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"],
    "brighter": ["brightnessctl", "-c", "backlight", "set", "+5%"],
    "dimmer": ["brightnessctl", "-c", "backlight", "-n", "set", "5%-"],
}


def read_control(*args):
    return subprocess.check_output(args, timeout=2, stderr=subprocess.DEVNULL,
                                   env=dict(os.environ, LC_ALL="C"), text=True).strip()


def backlight():
    name, kind, value, _, maximum = read_control("brightnessctl", "-c", "backlight", "-m").split(",")
    if kind != "backlight" or not 0 <= int(value) <= int(maximum) or int(maximum) < 1:
        raise ValueError
    return name, int(value), int(maximum)


def session_brightness(action):
    name, value, maximum = backlight()
    delta = max(1, round(maximum * .05))
    target = min(maximum, max(1, value + (delta if action == "brighter" else -delta)))
    read_control("busctl", "--allow-interactive-authorization=no", "call",
                 "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                 "org.freedesktop.login1.Session", "SetBrightness", "ssu",
                 "backlight", name, str(target))


def levels():
    volume = brightness = "—"
    try:
        output = read_control("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
        volume = str(round(100 * float(output.split()[1]))) + "%"
        if "[MUTED]" in output:
            volume += " (음소거)"
    except (OSError, ValueError, OverflowError, IndexError, subprocess.SubprocessError):
        pass
    try:
        _, value, maximum = backlight()
        brightness = str(round(100 * value / maximum)) + "%"
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return f"음량 {volume}   ·   밝기 {brightness}"


def model_status():
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=2)
    try:
        conn.request("GET", "/api/tags")
        response = conn.getresponse()
        if response.status != 200:
            return "모델 조회 실패"
        models = json.loads(response.read(262144))["models"]
        model = os.environ.get("YUUN_MODEL", "qwen3:4b")
        names = {item["name"] for item in models}
        if model in names or model + ":latest" in names:
            return "모델 준비됨"
        return "모델 미설치"
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        return "서버 미연결"
    finally:
        conn.close()


def ask(prompt):
    if not 1 <= len(prompt.strip()) <= 2000:
        return "질문은 1~2000자로 입력하세요."
    model = os.environ.get("YUUN_MODEL", "qwen3:4b")
    schema = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": [*ACTIONS, "none"]},
            "answer": {"type": "string"},
        },
        "required": ["action", "answer"],
    }
    payload = json.dumps(dict(
        model=model, prompt=prompt, stream=False, think=False, format=schema,
        options={"temperature": 0},
        system="Choose action first. 볼륨 또는 음량 낮추기=softer, 음량 높이기=louder, "
               "음소거 전환=mute, 밝기 낮추기=dimmer, 밝기 높이기=brighter. "
               "Only propose an explicit adjustment of one step (5%) or mute toggle. "
               "For other questions choose none and answer in the user's language. "
               "Never claim you performed an action. "
               'Example: 음량을 5% 낮춰 줘 → {"action":"softer","answer":"승인 필요"}\n'
               'Example: 인사해 줘 → {"action":"none","answer":"안녕하세요!"}\n'
               'Example: 2 더하기 2는? → {"action":"none","answer":"4입니다."}',
    ))
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=60)
    try:
        conn.request("POST", "/api/generate", payload, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status == 404:
            return "로컬 모델 설치와 이름을 확인하세요."
        if response.status != 200:
            return "로컬 모델 추론에 실패했습니다."
        answer = json.loads(response.read(131072))["response"]
        if isinstance(answer, str) and answer.strip():
            try:
                obj = json.loads(answer)
            except ValueError:
                return answer
            if isinstance(obj, dict) and isinstance(obj.get("answer"), str):
                action = obj.get("action")
                if not isinstance(action, str) or action not in ACTIONS:
                    action = ""
                if action:
                    return {"answer": "아직 변경하지 않았습니다. 위 버튼을 눌러 승인하세요.", "action": action}
                return obj["answer"]
            return answer
        return "모델 응답이 비어 있습니다."
    finally:
        conn.close()


def handle(action):
    if action == "levels":
        return levels()
    if action == "status":
        return model_status()
    if action == "ask":
        try:
            return ask(sys.stdin.readline(2002).rstrip("\n"))
        except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
            return "로컬 Ollama에 연결할 수 없거나 응답이 올바르지 않습니다."
    if action not in ACTIONS:
        return "지원하지 않는 작업입니다."
    try:
        try:
            subprocess.run(ACTIONS[action], timeout=4, check=True, capture_output=True,
                           env=dict(os.environ, LC_ALL="C"))
        except subprocess.CalledProcessError as error:
            if action not in ("dimmer", "brighter") or b"Permission denied" not in (error.stderr or b""):
                raise
            session_brightness(action)
        return "변경했습니다."
    except (OSError, ValueError, subprocess.SubprocessError):
        return "장치와 도구 설치 또는 권한을 확인하세요."


if __name__ == "__main__":
    result = handle(sys.argv[1])
    if sys.argv[1] == "ask":
        if isinstance(result, str):
            result = {"answer": result, "action": ""}
        print(json.dumps(result))
    else:
        print(result)
