"""검증 데이터로 모델 성적을 잰다. 앱과 같은 방식(첫 JSON 만 꺼내 검사)으로 채점한다.

    python evaluate.py --model /content/juni/merged          # 학습한 모델
    python evaluate.py --model Qwen/Qwen2.5-1.5B-Instruct --formats long --limit 100   # 학습 전과 비교

결과
  정답률: 정답 JSON 과 똑같이 맞힌 비율 (키 순서는 상관없다)
  실행 가능: 앱이 받아들이는 JSON 을 낸 비율 (정답이 아니어도)
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import app_contract as ac  # noqa: E402


def grade(raw, expected):
    """(정답 여부, 앱이 실행할 수 있는지)"""
    js = ac.extract_json(raw)
    if js is None:
        return False, False
    try:
        got = json.loads(js)
    except json.JSONDecodeError:
        return False, False
    ok, _ = ac.validate(got)
    return got == json.loads(expected), ok


@torch.no_grad()
def generate(model, tok, prompts, batch, max_new_tokens):
    tok.padding_side = "left"
    end_id = tok.convert_tokens_to_ids("<|im_end|>")
    outs = []
    for i in range(0, len(prompts), batch):
        chunk = prompts[i:i + batch]
        enc = tok(chunk, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        gen = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, eos_token_id=end_id,
                             pad_token_id=tok.pad_token_id)
        outs += tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--formats", default="short,long")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=80)
    ap.add_argument("--errors", default="", help="틀린 것을 저장할 파일")
    args = ap.parse_args()

    gpu = torch.cuda.is_available()
    # T4 처럼 bf16 이 없는 GPU 는 float32 (fp16 은 Qwen 에서 값이 넘칠 수 있다)
    dtype = torch.bfloat16 if gpu and torch.cuda.get_device_capability(0)[0] >= 8 else torch.float32
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=dtype).to("cuda" if gpu else "cpu").eval()

    with open(ROOT / "dataset" / "val.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    if args.limit:
        rows = rows[:args.limit]

    errors = []
    for fmt in args.formats.split(","):
        build = ac.build_prompt if fmt == "long" else ac.build_prompt_short
        raws = generate(model, tok, [build(r["command"]) for r in rows], args.batch, args.max_new_tokens)
        right, runnable = 0, 0
        per_kind = defaultdict(Counter)
        for r, raw in zip(rows, raws):
            ok, valid = grade(raw, r["output"])
            right += ok
            runnable += valid
            kind = json.loads(r["output"])["a"]
            per_kind[kind]["n"] += 1
            per_kind[kind]["ok"] += ok
            if not ok:
                errors.append({"format": fmt, "command": r["command"], "expected": r["output"], "got": raw.strip()})
        n = len(rows)
        print(f"[{fmt}] 정답률 {right / n:.1%} ({right}/{n}), 실행 가능 {runnable / n:.1%}")
        weak = sorted(per_kind.items(), key=lambda kv: kv[1]["ok"] / kv[1]["n"])[:5]
        print("   약한 종류: " + ", ".join(f"{k} {v['ok']}/{v['n']}" for k, v in weak))

    for e in errors[:15]:
        print(f"  틀림[{e['format']}] {e['command']!r}\n      정답 {e['expected']}\n      출력 {e['got'][:120]}")
    if args.errors:
        with open(args.errors, "w", encoding="utf-8") as f:
            for e in errors:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
