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
2. [ ] 학습 (Google Colab 무료 GPU, Qwen2.5-1.5B-Instruct + LoRA)
3. [ ] `.task` 파일로 변환 (MediaPipe)
4. [ ] 앱 설정에서 모델 파일 불러오기 (파일 이름에 `qwen` 이 들어가야 한다)

## 폴더

| 경로 | 내용 |
|---|---|
| `data/app_contract.py` | 앱과의 약속. 앱이 보내는 프롬프트, JSON 꺼내는 방식, 값 검사 규칙 |
| `data/persona.py` | 이름과 말투. 잡담 대답 목록 |
| `data/generate.py` | 학습 데이터 생성기 |
| `data/check.py` | 만든 데이터를 앱 규칙으로 다시 검사 |
| `dataset/train.jsonl`, `val.jsonl` | 생성된 데이터. 한 줄에 `{"command": ..., "output": ...}` |
| `dataset/samples.md` | 종류별 미리보기 |

## 데이터 다시 만들기

```bash
cd phone_ai/data
python3 generate.py   # dataset/ 에 다시 쓴다. 같은 seed 면 항상 같은 결과
python3 check.py      # 문제 0 이 나와야 한다
```

이름이나 말투를 바꾸려면 `persona.py` 의 `NAME` 과 대답 목록을 고친 뒤 다시 만든다.

## 알아둘 점

- 프롬프트(`app_contract.PROMPT_BODY`)는 APK 1.0 에서 꺼낸 것이고, APK 문자열과 한 글자도 다르지 않은지 확인했다.
  지금 앱에는 `nav`(길 안내)가 추가되어 프롬프트가 바뀌었을 수 있다. 현재 프롬프트를 받으면 이 파일을 바꾼다.
- `nav` 데이터는 폰비서 세션이 보내 준 규격 `{"a":"nav","to":"목적지"}` 을 따른다. `to` 에 어떤 값이 들어가는지는 아직 확인 중이다.
- 사실을 묻는 질문("손흥민 몇 살이야")은 모델이 지어내지 않도록 검색(`search`)으로 넘기게 학습시킨다.
- 대답(`say`)은 앱이 소리 내어 읽기 때문에 이모지, ㅋㅋ, 물결표를 쓰지 않는다.
