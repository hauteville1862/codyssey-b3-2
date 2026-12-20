"""Git 변경 사항 수집.

`git status`와 `git diff`만 실행해서 결과를 묶어 돌려준다.
AI 호출과 화면 출력은 하지 않는다(그래서 돈을 쓰지 않고 따로 시험할 수 있다).
"""

import os
import subprocess
from dataclasses import dataclass, field


class GitError(Exception):
    """Git 수집 중 생긴 문제. 메시지에 이유를 담는다."""


@dataclass
class GitChanges:
    branch: str
    files: list = field(default_factory=list)       # [(상태 2글자, 경로), ...]
    new_files: list = field(default_factory=list)   # 아직 add 안 한 새 파일 경로(내용은 보내지 않는다)
    unstaged_diff: str = ""                         # git diff        (add 전)
    staged_diff: str = ""                           # git diff --cached (add 후)

    @property
    def has_changes(self) -> bool:
        return bool(self.files)

    @property
    def diff_text(self) -> str:
        return "\n".join(d for d in (self.staged_diff, self.unstaged_diff) if d)

    @property
    def diff_line_count(self) -> int:
        # splitlines()는 세로 탭 같은 문자도 줄바꿈으로 세서, Git처럼 \n 개수로 센다.
        text = self.diff_text
        return text.count("\n") + 1 if text else 0


ROOT_ERROR = "Git 프로젝트 루트 디렉토리에서 실행하세요"


def check_repo_root(path: str = ".") -> None:
    """현재 폴더에 `.git`이 있는지 먼저 본다(D14). 없으면 Git을 부르지 않고 바로 알린다.

    `.git`이 진짜 저장소인지는 직접 따지지 않고 Git에게 맡긴다(_run_git 참고).
    """
    if not os.path.exists(os.path.join(path, ".git")):
        raise GitError(ROOT_ERROR)


def _run_git(args: list, cwd: str) -> str:
    # quotepath=false: 한글 파일 이름이 \354... 처럼 깨지지 않게 한다.
    # --git-dir=.git: Git은 원래 위 폴더로 올라가며 저장소를 찾는다. 저장소를 "현재 폴더의
    # .git"으로 못 박으면 찾아다니지 않으므로 하위 폴더에서 상위 저장소를 읽지 않는다.
    # 작업 폴더는 Git이 정하게 둔다(작업 폴더가 없는 bare 저장소는 Git이 거부한다).
    cmd = ["git", "--git-dir=.git", "-c", "core.quotepath=false"] + args
    # GIT_로 시작하는 환경변수(GIT_DIR, GIT_WORK_TREE, GIT_COMMON_DIR 등)는 저장소 위치를
    # 바꿀 수 있어서 모두 뺀다. LC_ALL=C는 오류 문구가 번역되지 않게 해서 아래 판별이 맞게 한다.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["LC_ALL"] = "C"
    try:
        result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True)
    except FileNotFoundError:
        raise GitError("git 명령을 찾을 수 없습니다. Git이 설치되어 있는지 확인하세요")
    if result.returncode != 0:
        reason = result.stderr.decode("utf-8", errors="replace").strip()
        if "not a git repository" in reason or "must be run in a work tree" in reason:
            raise GitError(ROOT_ERROR)
        raise GitError(f"`git {' '.join(args)}` 실행 실패: {reason}")
    return result.stdout.decode("utf-8", errors="replace")


def _parse_branch(header: str) -> str:
    """`## main...origin/main [ahead 1]` 같은 첫 줄에서 브랜치 이름만 꺼낸다."""
    text = header[3:] if header.startswith("## ") else header
    for prefix in ("No commits yet on ", "Initial commit on "):
        if text.startswith(prefix):
            return text[len(prefix):].strip()
    if text.startswith("HEAD (no branch)"):
        return "HEAD (브랜치 없음)"
    return text.split("...")[0].split(" ")[0]


def _parse_status(raw: str):
    """`git status --porcelain --branch -z` 결과를 (브랜치, 파일 목록, 새 파일 목록)으로 바꾼다.

    -z 형식은 항목을 NUL 문자로 나누므로 공백이나 한글이 든 파일 이름도 그대로 읽힌다.
    이름 바꾸기(R)·복사(C)는 바뀌기 전 이름이 다음 칸에 한 번 더 오므로 건너뛴다.
    """
    entries = raw.split("\0")
    branch = _parse_branch(entries[0]) if entries and entries[0].startswith("## ") else ""
    files, new_files = [], []
    i = 1 if branch else 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        status, path = entry[:2], entry[3:]
        files.append((status, path))
        if status == "??":
            new_files.append(path)
        if status[0] in "RC":
            i += 1
    return branch, files, new_files


def collect(cwd: str = ".") -> GitChanges:
    """루트 확인 → git status → git diff → git diff --cached 순서로 모은다."""
    check_repo_root(cwd)
    # -uall: 새 폴더 안의 파일도 하나씩 보여 줘서 파일 개수가 맞게 나온다.
    status_raw = _run_git(["status", "--porcelain", "--branch", "-z", "-uall"], cwd)
    branch, files, new_files = _parse_status(status_raw)
    diff_opts = ["--no-color", "--no-ext-diff"]
    unstaged = _run_git(["diff"] + diff_opts, cwd)
    staged = _run_git(["diff", "--cached"] + diff_opts, cwd)
    return GitChanges(
        branch=branch,
        files=files,
        new_files=new_files,
        unstaged_diff=unstaged.rstrip("\n"),
        staged_diff=staged.rstrip("\n"),
    )
