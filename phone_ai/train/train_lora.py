"""주니 학습: Qwen2.5-Instruct 에 LoRA 를 붙여 '한국어 명령 -> JSON' 을 가르친다.

    python train_lora.py --out /content/juni            # Colab GPU 에서
    python train_lora.py --base <작은 모델> --max-steps 3  # 코드가 도는지만 확인할 때

끝나면 --out 아래에
  adapter/  LoRA 가중치만 (작다)
  merged/   기반 모델에 LoRA 를 합친 전체 모델 (변환에 쓴다)
가 생긴다.

학습할 때 프롬프트는 두 가지를 섞는다.
  긴 형식: 앱이 지금 보내는 설명서 + 예시 + Command: "..." (app_contract.build_prompt)
  짧은 형식: 명령만 (app_contract.build_prompt_short)
그리고 절반은 맨 앞에 <|endoftext|> 를 붙인다. 폰의 MediaPipe 가 시작 토큰을 붙이는 경우와
안 붙이는 경우 모두 같은 답을 내게 하려는 것이다.
"""

import argparse
import json
import random
import sys
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
import app_contract as ac  # noqa: E402


def load_rows(name):
    with open(ROOT / "dataset" / f"{name}.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


class Encoder:
    def __init__(self, tok, long_ratio, start_ratio, seed):
        self.tok = tok
        self.long_ratio = long_ratio
        self.start_ratio = start_ratio
        self.rng = random.Random(seed)
        self.end_id = tok.convert_tokens_to_ids("<|im_end|>")
        self.start_id = tok.convert_tokens_to_ids("<|endoftext|>")

    def __call__(self, row):
        long = self.rng.random() < self.long_ratio
        prompt = ac.build_prompt(row["command"]) if long else ac.build_prompt_short(row["command"])
        p = self.tok(prompt, add_special_tokens=False)["input_ids"]
        full = self.tok(prompt + row["output"], add_special_tokens=False)["input_ids"]
        # 프롬프트와 정답을 따로 잘라도 이어 붙인 것과 같아야 정답 부분만 정확히 학습한다
        assert full[: len(p)] == p, f"토큰 경계가 어긋남: {row['command']!r}"
        o = full[len(p):] + [self.end_id]
        if self.rng.random() < self.start_ratio:
            p = [self.start_id] + p
        return {"input_ids": p + o, "labels": [-100] * len(p) + o}


class Collator:
    def __init__(self, pad_id):
        self.pad_id = pad_id

    def __call__(self, batch):
        n = max(len(b["input_ids"]) for b in batch)
        ids, labels, mask = [], [], []
        for b in batch:
            k = n - len(b["input_ids"])
            ids.append(b["input_ids"] + [self.pad_id] * k)
            labels.append(b["labels"] + [-100] * k)
            mask.append([1] * len(b["input_ids"]) + [0] * k)
        return {"input_ids": torch.tensor(ids), "labels": torch.tensor(labels),
                "attention_mask": torch.tensor(mask)}


class ListDataset(torch.utils.data.Dataset):
    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=float, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    # 4 x 4 = 한 번에 16 문장. 긴 형식 8개를 한꺼번에 넣으면 T4(15GB)에서 로짓(15만 단어 x 길이)이 버겁다
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--long-ratio", type=float, default=0.5, help="긴 형식 프롬프트 비율")
    ap.add_argument("--start-ratio", type=float, default=0.5, help="<|endoftext|> 를 앞에 붙이는 비율")
    ap.add_argument("--max-steps", type=int, default=-1, help="코드 확인용으로 몇 걸음만 돌릴 때")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out = Path(args.out)
    gpu = torch.cuda.is_available()
    # is_bf16_supported() 는 T4 처럼 bf16 을 흉내만 내는 GPU 에서도 True 라서 세대(8 이상)로 판단한다
    bf16 = gpu and torch.cuda.get_device_capability(0)[0] >= 8
    # T4: 가중치는 float32 로 두고 계산만 fp16 (자동 혼합 정밀도). Qwen 을 fp16 가중치로 두면 값이 넘칠 수 있다
    dtype = torch.bfloat16 if bf16 else torch.float32
    print(f"GPU: {torch.cuda.get_device_name(0) if gpu else '없음'} / dtype {dtype}")

    tok = AutoTokenizer.from_pretrained(args.base)
    enc = Encoder(tok, args.long_ratio, args.start_ratio, args.seed)
    train = [enc(r) for r in load_rows("train")]
    val = [enc(r) for r in load_rows("val")]
    print(f"학습 {len(train)}개, 검증 {len(val)}개, 가장 긴 것 {max(len(x['input_ids']) for x in train)} 토큰")

    model = AutoModelForCausalLM.from_pretrained(args.base, dtype=dtype)
    model.config.use_cache = False
    if hasattr(model, "activation_checkpointing_enable"):  # transformers 5 이후 이름
        model.activation_checkpointing_enable(activation_checkpointing_kwargs={"use_reentrant": False})
    else:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(
        r=args.lora_r, lora_alpha=args.lora_r * 2, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    ))
    model.print_trainable_parameters()

    targs = TrainingArguments(
        output_dir=str(out / "checkpoints"),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.03,  # 1보다 작으면 전체 걸음 수에 대한 비율
        weight_decay=0.0,
        logging_steps=10 if args.max_steps < 0 else 1,
        eval_strategy="epoch" if args.max_steps < 0 else "no",
        save_strategy="epoch" if args.max_steps < 0 else "no",
        save_total_limit=1,
        fp16=gpu and not bf16,
        bf16=bf16,
        train_sampling_strategy="group_by_length",  # 긴 형식과 짧은 형식을 따로 묶어 빈칸 채우기를 줄인다
        report_to=[],
        seed=args.seed,
        dataloader_num_workers=2 if gpu else 0,
        remove_unused_columns=False,
    )
    trainer = Trainer(model=model, args=targs, train_dataset=ListDataset(train),
                      eval_dataset=ListDataset(val), data_collator=Collator(tok.pad_token_id))
    trainer.train()

    model.save_pretrained(out / "adapter")
    merged = model.merge_and_unload()
    merged.config.use_cache = True
    merged.save_pretrained(out / "merged", safe_serialization=True)
    tok.save_pretrained(out / "merged")
    print(f"저장 완료: {out / 'adapter'}, {out / 'merged'}")


if __name__ == "__main__":
    main()
