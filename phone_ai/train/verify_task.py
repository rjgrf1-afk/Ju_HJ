"""완성된 .task 파일을 폰과 최대한 같은 방식으로 돌려 보고 채점한다.

.task 안의 TFLite 모델과 SentencePiece 토크나이저만 쓴다 (원래 HF 토크나이저는 안 쓴다).
폰의 MediaPipe 처럼 입력 글자에 바이트 변환을 거치고, 맨 앞에 시작 토큰을 붙이고,
탐욕(greedy) 방식으로 <|im_end|> 가 나올 때까지 생성한다.

    python verify_task.py --task /content/juni/task/juni-qwen2.5-1.5b.task --limit 40
"""

import argparse
import json
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np
import sentencepiece as spm
from ai_edge_litert import interpreter as interpreter_lib
from ai_edge_litert import pywrap_genai_ops

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app_contract as ac  # noqa: E402
from convert_to_task import START_TOKEN, bytes_to_unicode  # noqa: E402
from evaluate import grade  # noqa: E402


class PhoneLikeRunner:
    def __init__(self, task_path, threads=4):
        self.tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(task_path) as z:
            z.extractall(self.tmp.name)
        self.sp = spm.SentencePieceProcessor(model_file=str(Path(self.tmp.name) / "TOKENIZER_MODEL"))
        self.b2u = bytes_to_unicode()
        self.u2b = {v: k for k, v in self.b2u.items()}
        self.start_id = self.sp.piece_to_id(START_TOKEN)
        self.stop_ids = {self.sp.piece_to_id("<|im_end|>"), self.sp.piece_to_id("<|endoftext|>")}
        self.it = interpreter_lib.InterpreterWithCustomOps(
            custom_op_registerers=[pywrap_genai_ops.GenAIOpsRegisterer],
            model_path=str(Path(self.tmp.name) / "TF_LITE_PREFILL_DECODE"),
            num_threads=threads, experimental_default_delegate_latest_features=True)
        self.decode_runner = self.it.get_signature_runner("decode")
        self.prefills = {}
        for key in self.it.get_signature_list():
            if key.startswith("prefill"):
                r = self.it.get_signature_runner(key)
                self.prefills[r.get_input_details()["input_pos"]["shape"][0]] = r

    def encode(self, text):
        return self.sp.encode("".join(self.b2u[b] for b in text.encode("utf-8")))

    def decode(self, ids):
        s = "".join(self.sp.id_to_piece(i) for i in ids)
        return bytes(self.u2b.get(c, ord(c) & 0xFF) for c in s).decode("utf-8", "replace")

    def generate(self, prompt, max_new=80):
        ids = [self.start_id] + self.encode(prompt)
        n_prefill = len(ids) - 1
        size = min(s for s in self.prefills if s >= n_prefill)
        runner = self.prefills[size]
        details = runner.get_input_details()
        kv = {k: np.zeros(v["shape"], dtype=np.float32) for k, v in details.items() if "kv_cache" in k}
        tokens = np.zeros((1, size), dtype=np.int32)
        tokens[0, :n_prefill] = ids[:n_prefill]
        # 빈칸도 이어지는 위치에 쓴다. 0 으로 두면 캐시 갱신 방식에 따라 0번 자리를 덮어쓸 수 있다.
        # 빈칸 자리는 나중에 생성하면서 덮어쓰고, 진짜 토큰은 인과 마스크 때문에 뒤를 보지 않는다.
        pos = np.arange(size, dtype=np.int32)
        out = runner(tokens=tokens, input_pos=pos, **kv)
        out.pop("logits", None)
        kv, nxt, p, gen = out, ids[-1], n_prefill, []
        for _ in range(max_new):
            kv.update(tokens=np.array([[nxt]], dtype=np.int32), input_pos=np.array([p], dtype=np.int32))
            o = self.decode_runner(**kv)
            nxt = int(np.argmax(o.pop("logits")[0][-1]))
            if nxt in self.stop_ids:
                break
            gen.append(nxt)
            kv, p = o, p + 1
        return self.decode(gen)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--formats", default="short,long")
    args = ap.parse_args()

    runner = PhoneLikeRunner(args.task)
    with open(ROOT / "dataset" / "val.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f][: args.limit]
    for fmt in args.formats.split(","):
        build = ac.build_prompt if fmt == "long" else ac.build_prompt_short
        right = valid = 0
        t = time.time()
        for r in rows:
            raw = runner.generate(build(r["command"]))
            ok, v = grade(raw, r["output"])
            right += ok
            valid += v
            if not ok:
                print(f"  틀림[{fmt}] {r['command']!r} -> {raw.strip()[:100]} (정답 {r['output']})")
        n = len(rows)
        print(f"[{fmt}] .task 정답률 {right / n:.1%} ({right}/{n}), 실행 가능 {valid / n:.1%}, "
              f"평균 {(time.time() - t) / n:.1f}초/문장 (PC CPU 기준, 폰 속도와 다름)")


if __name__ == "__main__":
    main()
