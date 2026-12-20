"""형식 검사(formatter.py)를 나쁜 예·좋은 예로 시험한다. AI API를 부르지 않는다(비용 0).

실행: python eval/format_cases.py   (프로젝트 루트에서)
각 예마다 "틀린 점(problems)"과 "경고(warnings)"가 기대대로 나오는지 본다.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import formatter  # noqa: E402

STATUS = ["src/calc.py", "README.md", "tests/test_calc.py", "util.py"]


def title(n, prefix="fix: "):
    """prefix를 포함해 정확히 n자인 제목."""
    return prefix + "가" * (n - len(prefix))


# (이름, 글, 기대: 틀린 점에 들어 있어야 할 말 / None이면 틀린 점 0개, 경고에 들어 있어야 할 말 / None이면 경고 0개)
COMMIT_CASES = [
    ("좋은 예", f"{title(30)}\n\n- calc.py의 경계값 수정", None, None),
    ("좋은 예: 경로 전체와 조사", f"{title(30)}\n\n- src/calc.py에서 반환값 수정\n- README.md에 예시 추가", None, None),
    ("50자 제목은 경고 없음", f"{title(50)}\n\n- calc.py 수정", None, None),
    ("60자 제목 → 경고만", f"{title(60)}\n\n- calc.py 수정", None, "50자를 넘었습니다(60자)"),
    ("72자 제목 → 경고만", f"{title(72)}\n\n- calc.py 수정", None, "72자"),
    ("73자 제목", f"{title(73)}\n\n- calc.py 수정", "73자", None),
    ("type 없는 제목", "계산 버그 수정\n\n- calc.py 수정", "<type>: ", None),
    ("목록에 없는 type", "update: 계산 버그 수정\n\n- calc.py 수정", "<type>: ", None),
    ("커밋 불릿 3개", f"{title(30)}\n\n- calc.py 수정\n- README.md 수정\n- util.py 수정", "불릿(\"- \")이 3개", None),
    ("본문 없음", title(30), "불릿(\"- \")이 0개", None),
    ("제목 뒤 빈 줄 없음", f"{title(30)}\n- calc.py 수정", "빈 줄", None),
    ("불릿 아닌 본문 줄", f"{title(30)}\n\n- calc.py 수정\n자세한 설명입니다.", "불릿만", None),
    ("status에 없는 파일 이름만", f"{title(30)}\n\n- server.py와 config.py 수정", "파일 이름이 없다", None),
    ("파일 이름 4개", f"{title(30)}\n\n- calc.py, README.md 수정\n- test_calc.py, util.py 수정", "util.py의 이름은 지운다", None),
    ("비슷한 이름은 세지 않음", f"{title(30)}\n\n- mycalc.py만 수정", "파일 이름이 없다", None),
    ("코드블록", f"```\n{title(30)}\n\n- calc.py 수정\n```", "코드블록", None),
    ("빈 줄 2개", f"{title(30)}\n\n\n- calc.py 수정", "빈 줄을 정확히 하나", None),
    ("들여쓴 불릿", f"{title(30)}\n\n  - calc.py 수정", "불릿만", None),
    ("문장 끝 마침표와 조사는 인정", f"{title(30)}\n\n- 수정한 파일은 util.py.\n- README.md에 예시 추가", None, None),
    ("확장자가 이어진 이름은 세지 않음", f"{title(30)}\n\n- calc.py.bak만 정리", "파일 이름이 없다", None),
    ("경로가 이어진 이름은 세지 않음", f"{title(30)}\n\n- src/calc.py/old 정리", "파일 이름이 없다", None),
]

PR_OK_BODY = "## Why\n- 이유\n\n## What\n- calc.py 수정\n\n## How to Test\n- python main.py 실행"
PR_CASES = [
    ("좋은 예", f"TITLE: {title(40)}\n{PR_OK_BODY}", None, None),
    ("80자 PR 제목", f"TITLE: {title(80)}\n{PR_OK_BODY}", None, None),
    ("81자 PR 제목", f"TITLE: {title(81)}\n{PR_OK_BODY}", "81자", None),
    ("TITLE 줄 없음", PR_OK_BODY, "TITLE", None),
    ("How to Test 없음", f"TITLE: {title(40)}\n## Why\n- 이유\n\n## What\n- 수정", "섹션 헤더", None),
    ("섹션 순서 바뀜", f"TITLE: {title(40)}\n## What\n- 수정\n## Why\n- 이유\n## How to Test\n- 실행", "섹션 헤더", None),
    ("불릿 없는 섹션", f"TITLE: {title(40)}\n## Why\n- 이유\n## What\n## How to Test\n- 실행", "## What 섹션", None),
    ("들여쓴 헤더와 불릿", f"TITLE: {title(40)}\n## Why\n- 이유\n    ## What\n    - 수정\n## How to Test\n- 실행", "섹션 헤더", None),
    ("섹션 안 일반 문장", f"TITLE: {title(40)}\n## Why\n이유입니다.\n- 이유\n## What\n- 수정\n## How to Test\n- 실행", "불릿만", None),
]


# 이름이 같은 다른 파일(calc.py와 src/calc.py)은 따로 센다.
SAME_NAME_STATUS = ["calc.py", "src/calc.py", "util.py", "setup.py"]
SAME_NAME_CASES = [
    ("같은 이름 다른 파일 4개", f"{title(30)}\n\n- calc.py와 src/calc.py 수정\n- util.py, setup.py 정리", "4개", None),
    ("같은 이름이지만 3개", f"{title(30)}\n\n- calc.py와 src/calc.py 수정\n- util.py 정리", None, None),
]


def run(cases, check):
    failed = 0
    for name, text, want_problem, want_warning in cases:
        problems, warnings = check(text)
        ok_p = (not problems) if want_problem is None else any(want_problem in p for p in problems)
        ok_w = (not warnings) if want_warning is None else any(want_warning in w for w in warnings)
        ok = ok_p and ok_w
        failed += not ok
        print(f"{'OK ' if ok else 'XX '} {name}")
        if not ok:
            print(f"     틀린 점: {problems}\n     경고: {warnings}")
    return failed


def main():
    print("[commit 형식 검사]")
    failed = run(COMMIT_CASES, lambda t: formatter.check_commit(t, STATUS))
    failed += run(SAME_NAME_CASES, lambda t: formatter.check_commit(t, SAME_NAME_STATUS))
    print("\n[pr 형식 검사]")
    failed += run(PR_CASES, formatter.check_pr)
    total = len(COMMIT_CASES) + len(SAME_NAME_CASES) + len(PR_CASES)
    print(f"\n결과: {total - failed}/{total} 통과")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
