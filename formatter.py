"""형식 검사와 화면 출력(PLAN 6단계, D4·D7·D12·D13).

프롬프트는 규칙을 "부탁"하고, 여기서는 정말 지켰는지 코드로 "확인"한다.
검사 함수는 (틀린 점 목록, 경고 목록)을 돌려준다.
- 틀린 점: 규칙 위반. main.py가 이 목록을 프롬프트에 붙여 1번 다시 쓰게 한다(D7).
- 경고: 위반은 아니지만 알릴 것. 다시 쓰지 않고 화면에만 보여 준다(D13).
AI도 Git도 부르지 않는다. 글만 다뤄서 eval/format_cases.py로 돈 없이 시험할 수 있다.
"""

import re

from prompts import COMMIT_TYPES, PR_SECTIONS

COMMIT_TITLE_WARN = 50   # 권장 길이. 넘으면 경고만(D13)
COMMIT_TITLE_MAX = 72    # 최대 길이. 넘으면 다시 쓰기
PR_TITLE_MAX = 80
COMMIT_BULLETS = (1, 2)  # D12
COMMIT_FILES = (1, 3)    # D12

_TYPE_RE = re.compile(r"^(%s): \S" % "|".join(COMMIT_TYPES))


def _lines(text: str) -> list:
    return text.strip("\n").split("\n")


# 파일 이름 앞뒤 경계. 앞: 글자·숫자·./-가 붙어 있으면 다른 이름의 일부다(data.py 속 a.py, src/a.py 속 a.py).
# 뒤: 글자·숫자가 붙거나 "."·"/" 다음에 글자가 이어지면 다른 이름이다(a.py.bak, a.py/x).
# 뒤에 한글이나 문장 끝 마침표가 오는 것은 허용한다("a.py에", "a.py.").
_LEFT = r"(?<![A-Za-z0-9_./\-])"
_RIGHT = r"(?![A-Za-z0-9_\-]|[./][A-Za-z0-9_])"


def _find(token: str, body: str) -> int:
    m = re.search(_LEFT + re.escape(token) + _RIGHT, body)
    return m.start() if m else -1


def _mentions(body: str, paths: list) -> list:
    """본문에 나온 status 파일을 본문에 나온 순서로 돌려준다(D12). 전체 경로나 파일 이름 둘 다 인정한다.

    - 전체 경로(src/calc.py)가 나오면 그 파일로 센다.
    - 파일 이름만(calc.py) 나오면, 아직 세지 않은 같은 이름의 파일로 센다.
      같은 이름의 파일이 여럿이라 어느 것인지 모르면 이름 하나로 1번만 센다.
    status 목록에 없는 이름은 세지 않으므로, 지어낸 이름은 0개로 잡힌다.
    """
    hits = {}  # 화면에 보일 이름 -> 본문 속 위치
    claimed = set()
    for path in paths:
        if "/" in path:
            pos = _find(path, body)
            if pos >= 0:
                hits[path] = pos
                claimed.add(path)
    by_name = {}
    for path in paths:
        by_name.setdefault(path.rsplit("/", 1)[-1], []).append(path)
    for name, same in by_name.items():
        pos = _find(name, body)
        if pos >= 0 and any(p not in claimed for p in same):
            hits[name] = pos
    return sorted(hits, key=hits.get)


def check_commit(text: str, status_paths: list):
    problems, warnings = [], []
    if "```" in text:
        problems.append("코드블록(```)을 쓰지 않는다.")
    # 들여쓴 줄은 복사해 붙였을 때 모양이 달라지므로, 공백을 지우지 않은 원래 줄로 검사한다.
    lines = [l.rstrip() for l in _lines(text)]
    title = lines[0]

    if not _TYPE_RE.match(title):
        problems.append(f'제목이 "<type>: " 모양이 아니다. type은 {", ".join(COMMIT_TYPES)} 중 하나다. (지금 제목: "{title}")')
    if len(title) > COMMIT_TITLE_MAX:
        problems.append(f"제목이 {len(title)}자다. {COMMIT_TITLE_MAX}자 이내로 줄인다.")
    elif len(title) > COMMIT_TITLE_WARN:
        warnings.append(f"제목이 {COMMIT_TITLE_WARN}자를 넘었습니다({len(title)}자)")

    if len(lines) < 3 or lines[1] or not lines[2]:
        problems.append("제목 다음에 빈 줄을 정확히 하나 두고 본문을 쓴다.")
    body_lines = [l for l in lines[1:] if l]
    bullets = [l for l in body_lines if l.startswith("- ")]
    lo, hi = COMMIT_BULLETS
    if not lo <= len(bullets) <= hi:
        problems.append(f'본문 불릿("- ")이 {len(bullets)}개다. {lo}~{hi}개로 쓴다.')
    if len(bullets) != len(body_lines):
        problems.append('본문은 "- "로 시작하는 불릿만 쓴다.')

    named = _mentions("\n".join(body_lines), status_paths)
    lo, hi = COMMIT_FILES
    if len(named) < lo:
        problems.append(f"본문에 <status>의 파일 이름이 없다. 불릿 안에 바뀐 파일 이름을 {lo}~{hi}개 쓴다.")
    elif len(named) > hi:
        # 무엇을 남기고 무엇을 지울지 정확히 알려 줘야 다시 쓸 때 고쳐진다.
        keep, drop = ", ".join(named[:hi]), ", ".join(named[hi:])
        problems.append(
            f"본문에 <status>의 파일 이름이 {len(named)}개 있다({', '.join(named)}). "
            f"{keep}만 이름을 남기고, {drop}의 이름은 지운다. 나머지 파일은 \"그 외 {len(status_paths) - hi}개 파일\"처럼 개수로만 쓴다."
        )
    return problems, warnings


def split_pr(text: str):
    """PR 답을 (제목, 본문)으로 나눈다. TITLE 줄이 없으면 제목은 빈 글자다."""
    lines = _lines(text)
    first = lines[0].strip()
    if first.startswith("TITLE:"):
        return first[len("TITLE:"):].strip(), "\n".join(lines[1:]).strip("\n")
    return "", text.strip("\n")


def check_pr(text: str):
    problems, warnings = [], []
    if "```" in text:
        problems.append("코드블록(```)을 쓰지 않는다.")
    title, body = split_pr(text)
    if not title:
        problems.append('첫 줄을 "TITLE: <PR 제목>"으로 쓴다.')
    elif len(title) > PR_TITLE_MAX:
        problems.append(f"PR 제목이 {len(title)}자다. {PR_TITLE_MAX}자 이내로 줄인다.")

    # 헤더와 불릿은 줄 맨 앞에서 시작해야 Markdown으로 보인다. 들여쓴 줄은 인정하지 않는다.
    lines = [l.rstrip() for l in body.split("\n")]
    headers = [l[3:].strip() for l in lines if l.startswith("## ")]
    if headers != list(PR_SECTIONS):
        expected = ", ".join(f"## {s}" for s in PR_SECTIONS)
        got = ", ".join(f"## {h}" for h in headers) or "없음"
        problems.append(f"섹션 헤더는 {expected}를 이 순서로 한 번씩 쓴다. (지금: {got})")

    bullets = {s: 0 for s in PR_SECTIONS}
    current, stray = None, False
    for t in lines:
        if not t:
            continue
        if t.startswith("## "):
            current = t[3:].strip()
            continue
        if current in bullets and t.startswith("- "):
            bullets[current] += 1
        else:
            stray = True
    for section, n in bullets.items():
        if section in headers and n == 0:
            problems.append(f'## {section} 섹션에 "- "로 시작하는 불릿을 1개 이상 쓴다.')
    if stray:
        problems.append('섹션 안에는 줄 맨 앞에서 "- "로 시작하는 불릿만 쓰고(들여쓰기 없이), 섹션 밖에는 아무것도 쓰지 않는다.')
    return problems, warnings


def render_commit(text: str) -> str:
    """사용자가 검토하고 복사하기 쉽게 구분선으로 감싼다(미션 출력 예시 모양)."""
    header = "--- Commit Message ---"
    return f"{header}\n{text.strip()}\n{'-' * len(header)}"


def render_pr(text: str) -> str:
    title, body = split_pr(text)
    if not title:  # TITLE 줄이 끝까지 없으면 받은 글을 그대로 본문으로 보여 준다
        title = "(제목 없음)"
    return f"--- PR Title ---\n{title}\n\n--- PR Body ---\n{body.strip()}\n{'-' * len('--- PR Body ---')}"
