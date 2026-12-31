"""Installed as service.py in the temporary UI test tree only."""
import json
import os
import sys
from pathlib import Path

runtime = Path(os.environ["XDG_RUNTIME_DIR"])
if sys.argv[1] == "ask":
    assert input() == "test"
    (runtime / "asked").touch()
    print(json.dumps({"answer": "Test response", "action": "mute"}))
elif sys.argv[1] == "status":
    print("테스트 모델")
elif sys.argv[1] == "levels":
    print("음량 50%   ·   밝기 80%")
elif sys.argv[1] == "mute":
    (runtime / "approved").touch()
    print("OK")
else:
    raise ValueError
