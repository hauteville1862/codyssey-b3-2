"""커밋 메시지 / PR 초안 생성 CLI.

사용법: python main.py commit | python main.py pr
(1단계: Git 수집까지. AI 호출은 3단계에서 붙인다.)
"""

import argparse
import sys

import git_collector

TARGET_NAME = {"commit": "커밋 메시지를", "pr": "PR 초안을"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Git 변경 사항으로 커밋 메시지나 PR 초안을 만듭니다.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("commit", help="커밋 메시지 초안 생성")
    sub.add_parser("pr", help="PR 제목/본문 초안 생성")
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
        print(f"[INFO] 변경 사항이 없습니다. {TARGET_NAME[args.command]} 생성하지 않고 종료합니다.")
        return 0

    print(f"[INFO] Git status 수집 완료: {len(changes.files)}개 파일 변경 감지")
    print(f"[INFO] Git diff 수집 완료: {changes.diff_line_count}줄")
    if changes.new_files:
        print(f"[INFO] 새 파일 {len(changes.new_files)}개는 이름만 전달합니다(내용 제외)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
