"""커밋 메시지 / PR 초안 생성 CLI.

사용법: python main.py commit | python main.py pr
흐름: Git 수집 → (safe-mode) → 프롬프트 → AI 호출 → 형식 검사(틀리면 1번 다시 생성) → 구분선 출력
종료 코드: 0 성공(변경 없음 포함) / 1 오류(Git·키·첫 API 호출 실패)
          2 초안은 출력했지만 형식 검증 실패(규칙 위반이 남음, 잘림, 재생성 요청 실패) 또는 명령·옵션 사용법 오류(argparse)
"""

import argparse
import sys

import ai_client
import formatter
import git_collector
import prompts
import safe_mode

EXIT_INVALID = 2  # 초안은 보여 주되, 성공(0)·오류(1)와 구분되게 한다

TARGET_NAME = {"commit": "커밋 메시지를", "pr": "PR 초안을"}
DONE_NAME = {"commit": "커밋 메시지", "pr": "PR 초안"}


def _temperature(value: str) -> float:
    t = float(value)
    if not 0.0 <= t <= 1.0:
        raise argparse.ArgumentTypeError("0과 1 사이의 값이어야 합니다")
    return t


def _positive_int(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("1 이상의 정수여야 합니다")
    return n


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Git 변경 사항으로 커밋 메시지나 PR 초안을 만듭니다.")
    sub = parser.add_subparsers(dest="command", required=True)
    # 옵션은 명령 뒤에 쓴다. 예: python main.py commit --safe-mode
    # D15: 대시 2개(--temperature)가 기본이고, 미션 예시처럼 대시 1개(-temperature)로 써도 받는다.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--safe-mode", "-safe-mode",
        action="store_true",
        help=f"diff를 최대 {safe_mode.MAX_FILES}개 파일·{safe_mode.MAX_LINES}줄로 줄이고 키·이메일 모양을 가린 뒤 전송",
    )
    # E10: 코드를 고치지 않고 값만 바꿔 같은 diff로 다시 실행·비교할 수 있게 옵션으로 둔다.
    common.add_argument("--model", "-model", default=ai_client.DEFAULT_MODEL,
                        help=f"사용할 모델 (기본값: {ai_client.DEFAULT_MODEL})")
    common.add_argument("--temperature", "-temperature", type=_temperature, default=ai_client.DEFAULT_TEMPERATURE,
                        help=f"0~1. 낮을수록 결과가 일정합니다 (기본값: {ai_client.DEFAULT_TEMPERATURE})")
    common.add_argument("--max-tokens", "-max-tokens", type=_positive_int, default=ai_client.DEFAULT_MAX_TOKENS,
                        help=f"답의 최대 길이(토큰). 작으면 글이 잘립니다 (기본값: {ai_client.DEFAULT_MAX_TOKENS})")
    sub.add_parser("commit", parents=[common], help="커밋 메시지 초안 생성")
    sub.add_parser("pr", parents=[common], help="PR 제목/본문 초안 생성")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    try:
        changes = git_collector.collect(".")
    except git_collector.GitError as e:
        print(f"[ERROR] {e}")
        return 1

    if args.command == "pr":
        print(f"[INFO] 현재 브랜치: {changes.branch}")

    if not changes.has_changes:
        print(f"[INFO] 변경 사항이 없습니다. {TARGET_NAME[args.command]} 생성하지 않고 종료합니다. (AI API 호출 0회)")
        return 0

    print(f"[INFO] Git status 수집 완료: {len(changes.files)}개 파일 변경 감지")
    print(f"[INFO] Git diff 수집 완료: {changes.diff_line_count}줄")
    if changes.new_files:
        print(f"[INFO] 새 파일 {len(changes.new_files)}개는 이름만 전달합니다(내용 제외)")

    report = None
    if args.safe_mode:
        changes, report = safe_mode.apply(changes)
        for msg in report.messages():
            print(f"[INFO] {msg}")

    try:
        api_key = ai_client.get_api_key()  # 키가 없으면 요청을 보내기 전에 멈춘다(호출 0회)
    except ai_client.AIError as e:
        print(f"[ERROR] {e}")
        return 1

    is_commit = args.command == "commit"
    build = prompts.build_commit if is_commit else prompts.build_pr
    paths = [path for _, path in changes.files]

    def check(text):
        return formatter.check_commit(text, paths) if is_commit else formatter.check_pr(text)

    def ask(problems=None):
        system, user = build(changes, report, problems)
        return ai_client.generate(system, user, args.model, args.temperature, args.max_tokens, api_key=api_key)

    print(f"[INFO] AI API 요청 중... (model={args.model}, temperature={args.temperature}, "
          f"max_tokens={args.max_tokens})")
    calls = 1
    try:
        result = ask()
    except ai_client.AIError as e:
        print(f"[INFO] AI API 호출 횟수: {calls}회")
        print(f"[ERROR] {e}")
        return 1
    tokens = [result.input_tokens, result.output_tokens]
    problems, warnings = check(result.text)

    # D7: 규칙을 어겼으면 틀린 점을 붙여 1번만 다시 쓴다(호출은 최대 2번).
    # 잘린 답은 다시 보내도 또 잘리므로 다시 쓰지 않고, 잘린 글과 경고를 그대로 보여 준다.
    if problems and not result.truncated:
        print(f"[WARN] 형식 규칙 위반 {len(problems)}건 → 틀린 점을 알려 주고 1번 다시 생성합니다")
        for p in problems:
            print(f"       - {p}")
        calls = 2
        try:
            retry = ask(problems)
        except ai_client.AIError as e:
            # 다시 쓰기가 실패하면 첫 답을 버리지 않고 경고와 함께 보여 준다.
            print(f"[WARN] 다시 생성 실패: {e} → 첫 번째 답을 보여 줍니다")
        else:
            tokens = [tokens[0] + retry.input_tokens, tokens[1] + retry.output_tokens]
            result = retry
            problems, warnings = check(result.text)

    print(f"[INFO] AI API 호출 횟수: {calls}회 (입력 {tokens[0]}토큰, 출력 {tokens[1]}토큰)")
    # 규칙 위반이 남았거나 잘린 초안은 버리지 않고 보여 주되, 성공처럼 보이지 않게 한다.
    failed = bool(problems) or result.truncated
    if failed:
        print(f"[WARN] {DONE_NAME[args.command]} 형식 검증에 실패했습니다. 초안은 아래에 보여 주니, 경고를 확인하고 고쳐서 쓰세요")
    else:
        print(f"[DONE] {DONE_NAME[args.command]} 생성 완료")
    print()
    print(formatter.render_commit(result.text) if is_commit else formatter.render_pr(result.text))
    if result.truncated:
        if result.context_exceeded:
            print("[WARN] 컨텍스트 창이 가득 차 답이 잘렸습니다. --safe-mode로 보낼 diff를 줄여 보세요")
        else:
            print("[WARN] max_tokens에 걸려 답이 잘렸습니다. --max-tokens를 늘려 보세요")
    for p in problems:
        print(f"[WARN] 형식 규칙을 지키지 못했습니다: {p}")
    for w in warnings:
        print(f"[WARN] {w}")
    return EXIT_INVALID if failed else 0


if __name__ == "__main__":
    sys.exit(main())
