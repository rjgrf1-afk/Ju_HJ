"""학습한 모델(merged/)을 폰비서가 불러올 수 있는 MediaPipe .task 파일로 만든다.

    python convert_to_task.py --merged /content/juni/merged --out /content/juni/task

순서
  1. litert-torch 로 TFLite 변환 (int8 양자화). 1.5B 는 메모리를 약 20GB 쓴다
  2. Qwen 토크나이저를 SentencePiece 로 변환하고, 학습 데이터 전체에서 원래 토크나이저와
     토큰이 하나도 다르지 않은지 확인 (하나라도 다르면 멈춘다)
  3. MediaPipe 번들러로 .task 묶기

필요한 패키지: litert-torch, tensorflow-cpu, mediapipe==0.10.35, sentencepiece, transformers
리눅스 라이브러리: libgles2, libegl1 (MediaPipe 번들러가 불러온다. apt-get install -y libgles2 libegl1)
"""

import argparse
import glob
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import app_contract as ac  # noqa: E402

START_TOKEN = "<|endoftext|>"
STOP_TOKENS = ["<|im_end|>", "<|endoftext|>"]


def convert_tflite(merged, size, out, name, quantize, kv_len, prefill_lens):
    # 메모리를 덜 쓰는 방식으로 litert-torch 의 Qwen 예제를 돌린다 (qwen_to_tflite.py 참고)
    cmd = [sys.executable, str(Path(__file__).resolve().parent / "qwen_to_tflite.py"),
           f"--checkpoint_path={merged}", f"--model_size={size}", f"--output_path={out}",
           f"--output_name_prefix={name}", f"--quantize={quantize}", f"--kv_cache_max_len={kv_len}"]
    cmd += [f"--prefill_seq_lens={n}" for n in prefill_lens]
    print("TFLite 변환 시작 (몇십 분 걸릴 수 있어요)")
    subprocess.run(cmd, check=True)
    found = sorted(glob.glob(str(Path(out) / f"{name}*.tflite")))
    if not found:
        raise SystemExit("TFLite 파일이 만들어지지 않았어요")
    return found[-1]


def bytes_to_unicode():
    from litert_torch.generative.tools import tokenizer_to_sentencepiece_lib as lib
    return lib._bytes_to_unicode()


def build_tokenizer(merged, out_path):
    """토큰을 GPT-2 바이트 표기 그대로 둔 SentencePiece 모델을 만든다.
    폰에서는 번들의 enable_bytes_to_unicode_mapping 으로 같은 바이트 변환을 거친다."""
    import sentencepiece as spm
    from litert_torch.generative.tools import tokenizer_to_sentencepiece_lib as lib
    from transformers import AutoTokenizer

    hf = AutoTokenizer.from_pretrained(merged)
    # lib.convert() 는 Qwen 의 vocab.json 을 SentencePiece 파일로 착각하므로 직접 만든다
    proto = lib._build_spm_model_from_tokenizer(hf, "none").SerializeToString()
    Path(out_path).write_bytes(proto)

    sp = spm.SentencePieceProcessor()
    sp.LoadFromSerializedProto(proto)
    b2u = bytes_to_unicode()
    rows = []
    for name in ("train", "val"):
        with open(ROOT / "dataset" / f"{name}.jsonl", encoding="utf-8") as f:
            rows += [json.loads(line) for line in f]
    bad = total = 0
    for r in rows:
        for text in (ac.build_prompt(r["command"]), ac.build_prompt_short(r["command"])):
            text = text + r["output"] + "<|im_end|>"
            total += 1
            a = hf(text, add_special_tokens=False)["input_ids"]
            b = sp.encode("".join(b2u[x] for x in text.encode("utf-8")))
            bad += a != b
    print(f"토크나이저 확인: {total}개 문장 중 다른 것 {bad}개")
    if bad:
        raise SystemExit("토크나이저 변환 결과가 원래와 달라요. 이대로 쓰면 폰에서 성능이 떨어집니다.")
    return out_path


def bundle(tflite, spm_path, task_path):
    from mediapipe.tasks.python.genai import bundler

    # 프롬프트 템플릿은 넣지 않는다. 앱이 ChatML 형식을 직접 만들어 보내기 때문이다.
    bundler.create_bundle(bundler.BundleConfig(
        tflite_model=tflite,
        tokenizer_model=spm_path,
        start_token=START_TOKEN,
        stop_tokens=STOP_TOKENS,
        output_filename=task_path,
        enable_bytes_to_unicode_mapping=True,
    ))
    return task_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--merged", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="1.5b", choices=["0.5b", "1.5b", "3b"])
    ap.add_argument("--name", default="", help="기본값 juni-qwen2.5-<크기>. 'juni' 와 'qwen' 이 꼭 들어가야 한다")
    ap.add_argument("--quantize", default="dynamic_int8")
    ap.add_argument("--kv-len", type=int, default=1280, help="앱의 maxTokens(1024)보다 커야 한다")
    ap.add_argument("--prefill-lens", default="8,64,128,256,512,1024")
    ap.add_argument("--skip-tflite", default="", help="이미 만든 tflite 경로를 쓰려면 지정")
    args = ap.parse_args()

    name = args.name or f"juni-qwen2.5-{args.size}"
    assert "juni" in name and "qwen" in name.lower(), "파일 이름에 juni 와 qwen 이 모두 있어야 앱이 알맞은 형식을 고른다"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tflite = args.skip_tflite or convert_tflite(
        args.merged, args.size, str(out), name, args.quantize, args.kv_len,
        [int(x) for x in args.prefill_lens.split(",")])
    spm_path = build_tokenizer(args.merged, str(out / "tokenizer.spm.model"))
    task = bundle(tflite, spm_path, str(out / f"{name}.task"))
    size_mb = Path(task).stat().st_size / 1e6
    print(f"완성: {task} ({size_mb:.0f}MB)")


if __name__ == "__main__":
    main()
