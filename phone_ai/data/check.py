"""dataset/ 의 train.jsonl, val.jsonl 을 다시 읽어서 앱이 받아들일 수 있는지 검사한다."""
import json
import sys
from collections import Counter
from pathlib import Path

import app_contract as ac

root = Path(__file__).resolve().parent.parent / "dataset"
bad, kinds, cmds = 0, Counter(), {}
for name in ("train", "val"):
    for i, line in enumerate(open(root / f"{name}.jsonl", encoding="utf-8"), 1):
        row = json.loads(line)
        cmd, out = row["command"], row["output"]
        action = json.loads(out)
        ok, why = ac.validate(action)
        if not ok or ac.extract_json(out + ac.QWEN_END) != out or ac.sanitize(cmd) != cmd or not cmd:
            bad += 1
            print(f"{name}:{i} 문제: {cmd!r} -> {out} {why}")
        if cmd in cmds and cmds[cmd][0] != name:
            bad += 1
            print(f"학습/검증에 같은 문장: {cmd!r}")
        cmds[cmd] = (name, out)
        kinds[action["a"]] += 1
print(f"검사한 줄 {len(cmds)}, 문제 {bad}")
print(dict(kinds))
sys.exit(1 if bad else 0)
