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


def ask(prompt):
    if not 1 <= len(prompt.strip()) <= 2000:
        return "질문은 1~2000자로 입력하세요."
    model = os.environ.get("YUUN_MODEL", "qwen3:4b")
    schema = {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "action": {"type": "string", "enum": ["none", *ACTIONS]},
        },
        "required": ["answer", "action"],
    }
    payload = json.dumps(dict(
        model=model, prompt=prompt, stream=False, think=False, format=schema,
        system="Answer in the user's language. Propose one action only for an explicit "
               "request to adjust brightness or volume by 5% or toggle mute. "
               "Otherwise use none. Never claim the action has been applied.",
    ))
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=60)
    try:
        conn.request("POST", "/api/generate", payload, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            return "로컬 모델 설치와 이름을 확인하세요."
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
                return {"answer": obj["answer"], "action": action}
            return answer
        return "모델 응답이 비어 있습니다."
    finally:
        conn.close()


def handle(action):
    if action == "ask":
        try:
            return ask(sys.stdin.readline(2002).rstrip("\n"))
        except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
            return "로컬 Ollama에 연결할 수 없거나 응답이 올바르지 않습니다."
    if action not in ACTIONS:
        return "지원하지 않는 작업입니다."
    try:
        subprocess.run(ACTIONS[action], timeout=4, check=True, capture_output=True)
        return "변경했습니다."
    except (OSError, subprocess.SubprocessError):
        return "장치와 도구 설치 또는 권한을 확인하세요."


if __name__ == "__main__":
    result = handle(sys.argv[1])
    if sys.argv[1] == "ask":
        if isinstance(result, str):
            result = {"answer": result, "action": ""}
        print(json.dumps(result))
    else:
        print(result)
