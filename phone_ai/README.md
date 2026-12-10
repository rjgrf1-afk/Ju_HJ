# 주니: 폰비서에 넣을 자체 AI 모델

폰비서 앱(안드로이드, MediaPipe LLM Inference) 안에서 돌아가는 작은 언어 모델을 직접 학습시키는 프로젝트다.
모델이 하는 일은 한국어 명령 한 문장을 앱이 실행할 JSON 하나로 바꾸는 것이다.

```
"엄마한테 전화 좀 넣어줘"   -> {"a":"call","who":"엄마"}
"내일 아침 일곱시 반에 깨워줘" -> {"a":"alarm","h":7,"m":30}
"고마워"                   -> {"a":"none","say":"에이 뭘! 또 불러."}
```

## 진행 상황

1. [x] 학습 데이터 만들기 (`data/`, `dataset/`)
2. [x] 학습·변환 코드 (`train/`, `juni_train.ipynb`)
3. [ ] 노트북으로 학습 (Qwen2.5-1.5B-Instruct + LoRA)
4. [ ] `.task` 파일로 변환 (MediaPipe)
5. [ ] 앱 설정에서 모델 파일 불러오기 (파일 이름에 `juni` 와 `qwen` 이 들어가야 한다)

## 노트북 돌리기

1.5B 모델을 `.task` 로 바꿀 때 메모리를 약 20GB 쓴다 (이 저장소에서 직접 재 봤다).
Colab 무료는 12.7GB 라서 학습까지만 되고, **Kaggle 무료(약 29GB)는 처음부터 끝까지 된다.**

**Kaggle (추천)**
1. https://www.kaggle.com 로그인 → **Create → New Notebook** → **File → Import Notebook** 에서 아래 주소를 넣는다.
   `https://raw.githubusercontent.com/rjgrf1-afk/Ju_HJ/ccr-ef500182-fwi0gu/phone_ai/juni_train.ipynb`
2. 오른쪽 설정: **Accelerator → GPU T4 x2**, **Internet → On** (처음 한 번 휴대폰 인증).
3. 위에서부터 칸을 하나씩 실행한다. 결과물은 오른쪽 **Output → juni** 에 생긴다.

**Colab (학습까지만)**
1. https://colab.research.google.com/github/rjgrf1-afk/Ju_HJ/blob/ccr-ef500182-fwi0gu/phone_ai/juni_train.ipynb
2. **런타임 → 런타임 유형 변경 → T4 GPU** 후 1~4단계 실행. 결과는 구글 드라이브 `내 드라이브/juni`.

노트북을 고칠 때는 `train/make_notebook.py` 를 고치고 `python3 train/make_notebook.py` 로 다시 만든다.

## 폴더

| 경로 | 내용 |
|---|---|
| `data/app_contract.py` | 앱과의 약속. 앱이 보내는 프롬프트, JSON 꺼내는 방식, 값 검사 규칙 |
| `data/persona.py` | 이름과 말투. 잡담 대답 목록 |
| `data/generate.py` | 학습 데이터 생성기 |
| `data/check.py` | 만든 데이터를 앱 규칙으로 다시 검사 |
| `dataset/train.jsonl`, `val.jsonl` | 생성된 데이터. 한 줄에 `{"command": ..., "output": ...}` |
| `dataset/samples.md` | 종류별 미리보기 |
| `train/train_lora.py` | LoRA 학습. 긴/짧은 프롬프트와 시작 토큰 유무를 반반 섞는다. `merged/` 를 만든다 |
| `train/evaluate.py` | 검증 데이터로 채점 (정확히 같은 JSON / 앱이 실행 가능한 JSON) |
| `train/convert_to_task.py` | TFLite 변환 → 토크나이저 확인 → MediaPipe `.task` 묶기 |
| `train/verify_task.py` | `.task` 안의 모델과 토크나이저만으로 폰처럼 돌려서 채점 |
| `train/make_notebook.py` | `juni_train.ipynb` 생성기 |
| `juni_train.ipynb` | Kaggle/Colab 에서 칸만 차례로 실행하면 학습부터 `.task` 까지 |

## 데이터 다시 만들기

```bash
cd phone_ai/data
python3 generate.py   # dataset/ 에 다시 쓴다. 같은 seed 면 항상 같은 결과
python3 check.py      # 문제 0 이 나와야 한다
```

이름이나 말투를 바꾸려면 `persona.py` 의 `NAME` 과 대답 목록을 고친 뒤 다시 만든다.

## 알아둘 점

- 프롬프트(`app_contract.PROMPT_BODY`)는 폰비서 1.0.2 기준이다. APK 1.0 문자열과 대조했고,
  폰비서 세션이 보내 준 1.0.2 전문과도 한 글자도 다르지 않은지 확인했다.
- 앱은 명령을 ① 기억 ② 규칙 ③ 앱 이름만 말한 경우 ④ AI 순서로 처리한다. AI까지 오는 건 규칙이 못 잡은
  돌려 말하기("어두워서 안 보여")라서, 그런 문장(`natural`)을 많이 넣었다.
- `nav`: 목적지는 조사를 뺀 대표 이름으로 쓴다(우리 집 → 집, 부모님 댁 → 본가). 목적지 없이 "내비 켜줘"는
  `{"a":"nav","to":""}`. 말에 내비 앱 이름이 있을 때만 `via`(tmap, kakaonavi, naver, kakaomap, google)를 붙인다.
- 짧은 프롬프트: 파일 이름에 `juni` 가 있으면 앱이 설명서 없이 명령만 보내도록 바꿀 예정이다
  (`app_contract.build_prompt_short`). 학습은 긴 형식과 짧은 형식을 섞어서 한다.
  최종 파일 이름 예: `juni-qwen2.5-1.5b.task` (`qwen` 과 `juni` 가 둘 다 들어가야 한다).
- 사실을 묻는 질문("손흥민 몇 살이야")은 모델이 지어내지 않도록 검색(`search`)으로 넘기게 학습시킨다.
- 대답(`say`)은 앱이 소리 내어 읽기 때문에 이모지, ㅋㅋ, 물결표를 쓰지 않는다.
