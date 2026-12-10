"""juni_train.ipynb 를 만든다. 노트북을 고칠 때는 이 파일을 고치고 다시 돌린다.

    python make_notebook.py

노트북은 Kaggle 과 Google Colab 둘 다에서 돈다.
- Kaggle (무료, 메모리 약 29GB): 학습부터 .task 까지 전부
- Colab 무료 (메모리 12.7GB): 학습과 채점까지만. 1.5B 변환은 메모리가 약 20GB 필요해서 안 된다
"""

import json
from pathlib import Path

REPO = "https://github.com/rjgrf1-afk/Ju_HJ.git"
BRANCH = "ccr-ef500182-fwi0gu"
TRAIN_PKGS = "transformers==5.27.0 peft==0.22.0 accelerate==1.16.0"
CONVERT_PKGS = "litert-torch==0.10.0 tensorflow-cpu==2.22.0 mediapipe==0.10.35 sentencepiece transformers==5.27.0"
TASK_NAME = "juni-qwen2.5-1.5b"
MIN_RAM_GB = 24  # 1.5B 변환 최고 사용량(약 20GB, 직접 잰 값) + 여유

cells = []


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip("\n")})


def code(text):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": text.strip("\n")})


md(f"""
# 주니 만들기: 학습부터 `.task` 파일까지

폰비서 앱에 넣을 AI **주니**를 학습시키고, 앱이 불러올 수 있는 `{TASK_NAME}.task` 파일로 만듭니다.
위에서부터 칸을 하나씩 실행하면 됩니다 (칸 왼쪽의 ▶ 버튼, 또는 Shift+Enter).

### 어디서 돌리나요?
| | Kaggle (추천) | Google Colab 무료 |
|---|---|---|
| 학습 (1~4단계) | 됨 | 됨 |
| `.task` 만들기 (5~6단계) | 됨 (메모리 약 29GB) | **안 됨** (메모리 12.7GB, 약 20GB 필요) |
| 결과 저장 위치 | 오른쪽 Output 의 `juni` 폴더 | 구글 드라이브 `내 드라이브/juni` |

**Kaggle 준비:** 오른쪽 설정에서 **Accelerator → GPU T4 x2**, **Internet → On** (처음 한 번 휴대폰 인증이 필요해요).
**Colab 준비:** 메뉴 **런타임 → 런타임 유형 변경 → T4 GPU**.

| 단계 | 하는 일 | 걸리는 시간 (대략) |
|---|---|---|
| 1 | 준비 (코드 받기) | 2분 |
| 2 | 학습 전 실력 보기 (건너뛰어도 됨) | 3분 |
| 3 | 학습 | 40~70분 |
| 4 | 학습 후 실력 보기 | 5분 |
| 5 | `.task` 파일 만들기 | 20~40분 |
| 6 | 폰처럼 돌려 보기 | 5분 |
""")

md("## 0. GPU 와 메모리 확인")
code("""
!nvidia-smi --query-gpu=name,memory.total --format=csv
!free -g | head -2
""")

md("""
## 1. 준비
Colab 에서는 구글 드라이브 연결을 허용해 달라는 창이 뜹니다. 결과물을 저장하는 데 써요.
""")
code(f"""
import os
KAGGLE = os.path.exists('/kaggle/working')
if KAGGLE:
    SAVE = '/kaggle/working/juni'   # 오른쪽 Output 에서 내려받는다
    WORK = '/tmp/juni'              # 큰 중간 파일은 저장 공간이 넉넉한 곳에
else:
    from google.colab import drive
    drive.mount('/content/drive')
    SAVE = '/content/drive/MyDrive/juni'
    WORK = '/content/juni'
CODE = '/tmp/Ju_HJ'
os.environ['CUDA_VISIBLE_DEVICES'] = '0'  # GPU 가 둘이어도 하나만 쓴다
os.makedirs(SAVE, exist_ok=True)

!rm -rf {{CODE}}
!git clone -q -b {BRANCH} {REPO} {{CODE}}
!pip install -q {TRAIN_PKGS}
print('준비 완료. 결과는 여기에 저장돼요:', SAVE)
""")

md("""
## 2. 학습 전 실력 보기 (건너뛰어도 됩니다)
아무것도 가르치지 않은 Qwen 이 앱의 지금 프롬프트로 얼마나 맞히는지 봅니다. 학습 후와 비교하는 용도예요.
""")
code("""
!python {CODE}/phone_ai/train/evaluate.py --model Qwen/Qwen2.5-1.5B-Instruct --formats long --limit 100
""")

md("""
## 3. 학습
7천 개 정도의 '명령 → JSON' 예시를 두 번 반복해서 배웁니다. 진행 막대와 loss(작을수록 좋음)가 나와요.
""")
code("""
!python {CODE}/phone_ai/train/train_lora.py --out {WORK}
!cp -r {WORK}/adapter {SAVE}/
print('학습 결과(adapter)를 저장했어요')
""")

md("""
## 4. 학습 후 실력 보기
짧은 형식(명령만)과 긴 형식(앱의 지금 프롬프트) 둘 다 채점합니다. 틀린 문장은 `errors.jsonl` 에 저장돼요.
""")
code("""
!python {CODE}/phone_ai/train/evaluate.py --model {WORK}/merged --errors {SAVE}/errors.jsonl
""")

md(f"""
## 5. `.task` 파일 만들기
메모리가 {MIN_RAM_GB}GB 보다 적으면 (Colab 무료) 여기서 멈추고 이유를 알려 줍니다.
변환 도구는 학습 도구와 버전이 부딪히지 않도록 따로 설치해요.
토크나이저가 학습 때와 한 글자라도 다르게 동작하면 멈추도록 되어 있습니다.
""")
code(f"""
import psutil
ram = psutil.virtual_memory().total / 1e9
assert ram >= {MIN_RAM_GB}, (f'이 런타임은 메모리가 {{ram:.0f}}GB 라서 1.5B 모델 변환에 모자라요 (약 20GB 필요). '
                     'Kaggle 에서 이 노트북을 처음부터 돌려 주세요.')

!apt-get -qq install -y libgles2 libegl1 > /dev/null
!pip install -q uv
!uv venv -q -p 3.12 /tmp/cvt
!VIRTUAL_ENV=/tmp/cvt uv pip install -q {CONVERT_PKGS}
!/tmp/cvt/bin/python {{CODE}}/phone_ai/train/convert_to_task.py --merged {{WORK}}/merged --out {{WORK}}/task --name {TASK_NAME}
!cp {{WORK}}/task/{TASK_NAME}.task {{SAVE}}/
!ls -la {{SAVE}}
""")

md("""
## 6. 폰처럼 돌려 보기
`.task` 파일 안의 모델과 토크나이저만으로 문장을 돌려서 채점합니다. 폰에서도 이 결과와 거의 같게 나와야 해요.
(여기서 재는 속도는 클라우드 CPU 기준이라 폰 속도와는 다릅니다.)
""")
code(f"""
!/tmp/cvt/bin/python {{CODE}}/phone_ai/train/verify_task.py --task {{WORK}}/task/{TASK_NAME}.task --limit 30
""")

md(f"""
## 7. 폰에 넣기
1. `{TASK_NAME}.task` (약 1.6GB) 를 폰으로 옮깁니다.
   - Kaggle: 오른쪽 **Output → juni** 에서 내려받은 뒤, PC 에서 USB 나 구글 드라이브로 폰에 옮기기
   - Colab: 폰의 구글 드라이브 앱에서 `juni` 폴더의 파일을 다운로드
2. 폰비서 앱 → 설정 → 폰 AI 모델 불러오기 → 그 파일을 고릅니다.
3. 파일 이름은 바꾸지 마세요. 이름에 `juni` 와 `qwen` 이 들어 있어야 앱이 알맞은 형식으로 말을 겁니다.
""")

nb = {
    "nbformat": 4, "nbformat_minor": 5,
    "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                 "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python"}},
    "cells": cells,
}
out = Path(__file__).resolve().parent.parent / "juni_train.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("만들었어요:", out)
