"""폰비서 앱(com.local.phoneassistant 1.0.2)과 모델 사이의 약속.

APK 1.0 을 분석한 내용에, 폰비서 세션이 1.0.2 코드에서 뽑아 보내 준 변경점(nav)을 더했다.
- build_prompt: LocalLlm.buildPrompt 와 같은 문자열을 만든다.
- extract_json: LocalLlm.interpret 이 쓰는 정규식으로 첫 JSON을 꺼낸다.
- validate: ActionJson.decode 가 받아들이는 값인지 검사한다.

앱 코드가 바뀌면 이 파일도 같이 바꿔야 한다.
"""

import json
import re

PROMPT_BODY = """You convert a Korean phone command into exactly ONE JSON object. Output JSON only.
Allowed forms:
{"a":"open","app":"앱 이름"}
{"a":"call","who":"사람"}
{"a":"sms","who":"사람","text":"내용"}
{"a":"alarm","h":7,"m":30}
{"a":"timer","sec":300}
{"a":"search","q":"검색어","in":"youtube|naver|google"}
{"a":"tap","text":"버튼 글자"}
{"a":"type","text":"입력할 글"}
{"a":"scroll","dir":"down|up"}
{"a":"key","k":"back|home|recents|notifications|lock|screenshot"}
{"a":"volume","dir":"up|down|mute"}
{"a":"flash","on":true}
{"a":"settings","p":"wifi|bluetooth|internet|display|battery|sound"}
{"a":"nav","to":"목적지"}
{"a":"read"}
{"a":"time"}
{"a":"none","say":"짧은 한국어 답변"}
Examples:
"카톡 좀 켜줄래" -> {"a":"open","app":"카카오톡"}
"엄마한테 전화 좀 넣어줘" -> {"a":"call","who":"엄마"}
"내일 아침 일곱시 반에 깨워줘" -> {"a":"alarm","h":7,"m":30}
"유튜브에서 고양이 영상 좀 보여줘" -> {"a":"search","q":"고양이 영상","in":"youtube"}
"소리가 너무 커" -> {"a":"volume","dir":"down"}
"3분 있다가 알려줘" -> {"a":"timer","sec":180}
"어두워서 안 보여" -> {"a":"flash","on":true}
"퇴근하자 집까지 안내 부탁" -> {"a":"nav","to":"집"}
"고마워" -> {"a":"none","say":"천만에요!"}
Command: \""""

# 모델이 답을 끝냈다는 표시. 학습할 때 JSON 뒤에 붙인다.
QWEN_END = "<|im_end|>"
GEMMA_END = "<end_of_turn>"


def sanitize(text: str) -> str:
    """앱이 사용자 말을 프롬프트에 넣기 전에 하는 처리와 같다 (trim 후 바꾸고 200자 자르기)."""
    return text.strip().replace('"', "'").replace("\n", " ")[:200]


def build_prompt(command: str, model_name: str = "qwen") -> str:
    """앱이 모델에게 보내는 긴 프롬프트(설명서 + 예시 + 명령)를 그대로 만든다.

    앱은 모델 파일의 표시 이름에 'qwen'이 들어 있으면 Qwen(ChatML) 형식,
    아니면 Gemma 형식을 쓴다. 시스템 메시지는 넣지 않는다.
    파일 이름은 .task 나 .bin 으로 끝나야 앱이 받아들인다.
    """
    body = PROMPT_BODY + sanitize(command) + '"'
    if "qwen" in (model_name or "").lower():
        return "<|im_start|>user\n" + body + "<|im_end|>\n<|im_start|>assistant\n"
    return "<start_of_turn>user\n" + body + "<end_of_turn>\n<start_of_turn>model\n"


def build_prompt_short(command: str) -> str:
    """짧은 프롬프트: 설명서 없이 명령만 보낸다.

    폰비서 세션이 앱에 넣기로 한 분기(파일 이름에 'juni'가 있을 때)와 같은 형식이다.
    """
    return "<|im_start|>user\n" + sanitize(command) + "<|im_end|>\n<|im_start|>assistant\n"


def to_json(action: dict) -> str:
    """학습 정답으로 쓸 한 줄짜리 JSON. 'a'가 맨 앞에 오도록 dict 순서를 지킨다."""
    return json.dumps(action, ensure_ascii=False, separators=(",", ":"))


_JSON_RE = re.compile(r"\{[^{}]*\}")


def extract_json(raw: str):
    m = _JSON_RE.search(raw)
    return m.group(0) if m else None


SETTINGS_PANELS = {"wifi", "bluetooth", "internet", "display", "battery", "sound", "main"}
GLOBAL_KEYS = {"back", "home", "recents", "notifications", "lock", "screenshot", "quick_settings"}
VOLUME_DIRS = {"up", "down", "mute"}
SCROLL_DIRS = {"up", "down"}
SEARCH_ENGINES = {"youtube", "naver", "google"}
NAV_APPS = {"tmap", "kakaonavi", "naver", "kakaomap", "google"}
MAX_VALUE = 300  # 앱은 모든 문자열 값을 trim 후 300자로 자른다


def _s(obj, key):
    v = obj.get(key, "")
    return v.strip() if isinstance(v, str) else ""


def validate(action: dict):
    """앱의 ActionJson.decode 가 이 값을 받아들이면 (True, ""), 아니면 (False, 이유)."""
    a = _s(action, "a").lower()
    for k, v in action.items():
        if isinstance(v, str) and len(v.strip()) > MAX_VALUE:
            return False, f"{k} 가 {MAX_VALUE}자 초과"
    if a == "open":
        return (bool(_s(action, "app")), "app 비어 있음")
    if a == "call":
        return (bool(_s(action, "who")), "who 비어 있음")
    if a == "sms":
        if not _s(action, "who"):
            return False, "who 비어 있음"
        return ("text" in action and isinstance(action["text"], str), "text 없음")
    if a == "alarm":
        h, m = action.get("h"), action.get("m")
        ok = isinstance(h, int) and isinstance(m, int) and 0 <= h < 24 and 0 <= m < 60
        return ok, f"시간 범위 밖 h={h} m={m}"
    if a == "timer":
        sec = action.get("sec")
        return (isinstance(sec, int) and 1 <= sec <= 86400, f"sec 범위 밖 {sec}")
    if a == "search":
        if not _s(action, "q"):
            return False, "q 비어 있음"
        return (_s(action, "in") in SEARCH_ENGINES, f"in 값 이상 {action.get('in')}")
    if a in ("tap", "type"):
        return (bool(_s(action, "text")), "text 비어 있음")
    if a == "scroll":
        return (_s(action, "dir") in SCROLL_DIRS, f"dir 값 이상 {action.get('dir')}")
    if a == "key":
        return (_s(action, "k") in GLOBAL_KEYS, f"k 값 이상 {action.get('k')}")
    if a == "volume":
        return (_s(action, "dir") in VOLUME_DIRS, f"dir 값 이상 {action.get('dir')}")
    if a == "flash":
        return (isinstance(action.get("on"), bool), "on 은 true/false")
    if a == "settings":
        return (_s(action, "p").lower() in SETTINGS_PANELS, f"p 값 이상 {action.get('p')}")
    if a == "nav":  # 1.0.2 에서 추가. to 가 "" 이면 목적지 없이 내비 앱만 연다
        if not isinstance(action.get("to"), str):
            return False, "to 없음"
        if "via" in action and _s(action, "via") not in NAV_APPS:
            return False, f"via 값 이상 {action.get('via')}"
        return True, ""
    if a in ("read", "time"):
        return True, ""
    if a == "none":
        say = _s(action, "say")
        if not say:
            return False, "say 비어 있음"
        if len(say) > 200:
            return False, "say 200자 초과"
        return True, ""
    return False, f"모르는 a 값 {a}"
