"""temperature·max-tokens 실험(E06·E12·E13). 실제 AI API를 부른다(설정 4개 × 3번 = 12회 호출).

실행(프로젝트 루트에서): AI_API_KEY="..." python eval/experiment.py
같은 Git 변경(prompt_eval.py의 c2_five_files: 파일 5개 수정)으로 PR 초안을 설정마다 3번씩 만들고,
설정별로 ① 3번 중 같은 답이 나온 횟수 ② 답 글자 수 ③ 잘림 여부를 표로 출력한다. 결과는 eval/experiment.md에 옮겨 적는다.

캐시 주의: 코디세이 서버는 똑같은 요청에 저장해 둔 답을 돌려준다(응답 id가 msg_cache_pub-…, 입력 토큰 0).
그대로 반복하면 temperature와 상관없이 같은 답이 나와서 흔들림을 잴 수 없다.
그래서 이 실험에서만 요청 맨 끝에 "실행 고유 id + 반복 번호" 한 줄을 붙여 요청을 서로 다르게 만든다.
실행 고유 id는 실행할 때마다 새로 만들어서, 실험을 다시 돌려도 이전 실행의 저장된 답을 받지 않는다. CLI(main.py)는 바꾸지 않는다.
그래도 입력 0토큰인 응답이 있으면 표의 '캐시 응답' 칸에 센다.
재생성 없이 1번 호출한 답 그대로를 비교한다(파라미터의 영향만 보려고).
"""

import difflib
import itertools
import os
import sys
import tempfile
import uuid
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import ai_client  # noqa: E402
import formatter  # noqa: E402
import git_collector  # noqa: E402
import prompts  # noqa: E402
from prompt_eval import CASES, make_case  # noqa: E402

CASE = "c2_five_files"
RUNS = 3
SETTINGS = [(0.0, 1000), (1.0, 1000), (0.0, 100), (1.0, 100)]


def similarity(texts) -> float:
    """답끼리 얼마나 같은지(0~1). 모든 쌍의 difflib 비율 평균. 1이면 글자까지 같다."""
    pairs = list(itertools.combinations(texts, 2))
    return sum(difflib.SequenceMatcher(None, a, b).ratio() for a, b in pairs) / len(pairs)


def main():
    if not os.environ.get("AI_API_KEY"):
        print("[ERROR] AI_API_KEY 환경변수가 필요합니다(실제 API를 부릅니다).")
        return 1
    case = next(c for c in CASES if c[0] == CASE)
    rows = []
    with tempfile.TemporaryDirectory() as base:
        changes = git_collector.collect(make_case(base, *case))
    system, user = prompts.build_pr(changes)
    run_id = uuid.uuid4().hex[:8]  # 실행마다 다른 값
    print(f"실행 id: {run_id}")

    for temperature, max_tokens in SETTINGS:
        results = []
        for i in range(1, RUNS + 1):
            nonce = f"\n\n(실험 반복 번호: {run_id}, t={temperature}, max={max_tokens}, {i}번째. 이 줄은 무시한다.)"
            r = ai_client.generate(system, user + nonce, temperature=temperature, max_tokens=max_tokens)
            problems, _ = formatter.check_pr(r.text)
            results.append((r, problems))
        same = Counter(r.text for r, _ in results).most_common(1)[0][1]
        rows.append((temperature, max_tokens, same, results))
        print(f"\n######## temperature={temperature}, max_tokens={max_tokens}")
        for i, (r, problems) in enumerate(results, 1):
            print(f"--- {i}번째 (글자 {len(r.text)}, 출력 {r.output_tokens}토큰, 입력 {r.input_tokens}토큰, "
                  f"잘림 {'예' if r.truncated else '아니요'}, 형식 {'통과' if not problems else '위반 ' + str(len(problems)) + '건'})")
            print(r.text)

    print("\n| temperature | max_tokens | 3번 중 같은 답 | 답끼리 유사도 | 글자 수(1·2·3번째) | 출력 토큰 | 잘림 | 형식 통과 | 캐시 응답(입력 0토큰) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for t, mt, same, results in rows:
        lengths = " · ".join(str(len(r.text)) for r, _ in results)
        tokens = " · ".join(str(r.output_tokens) for r, _ in results)
        cut = sum(r.truncated for r, _ in results)
        ok = sum(not p for _, p in results)
        cached = sum(r.input_tokens == 0 for r, _ in results)
        sim = similarity([r.text for r, _ in results])
        print(f"| {t} | {mt} | {same}/{RUNS} | {sim:.2f} | {lengths} | {tokens} | {cut}/{RUNS} | {ok}/{RUNS} | {cached}/{RUNS} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
