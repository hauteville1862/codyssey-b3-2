"""--safe-mode: AI로 보내기 전에 diff를 줄이고 민감정보 모양을 가린다(D8).

글자만 다룬다. Git도 AI도 부르지 않아서 따로 시험할 수 있다.
정규식은 알려진 모양만 잡으므로 "완전히 안전하다"고 보장하지 않는다.
"""

import re
from dataclasses import dataclass, field, replace

from git_collector import GitChanges

MAX_FILES = 10
MAX_LINES = 200
MASK = "[MASKED]"

# (이름, 정규식). 위에서부터 차례로 적용한다. 키 모양을 먼저 가려야 아래 규칙과 겹치지 않는다.
_TOKEN_PATTERNS = [
    ("API 키(sk-)", re.compile(r"sk-[A-Za-z0-9_\-]{16,}")),
    ("GitHub 토큰", re.compile(r"github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{20,}")),
    ("AWS 키", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Google 키", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
]

# 이름에 KEY·SECRET·TOKEN·PASSWORD가 든 변수의 값. 대소문자는 가리지 않는다(api_key도 잡는다).
#   name = value      → `=` 뒤 값은 따옴표가 없어도 가린다(`==` 비교는 제외)
#   "name": "value"   → `:` 뒤 값은 따옴표가 있을 때만 가린다(`api_key: str` 같은 타입 표기 제외)
# 따옴표로 감싼 값은 같은 종류의 닫는 따옴표까지 통째로 가린다("a b"의 b가 남지 않게).
# 닫는 따옴표가 그 줄에 없으면 줄 끝까지 가린다.
_NAME = r"[A-Za-z0-9_.\-]*(?:key|secret|token|password)[A-Za-z0-9_.\-]*"
_QUOTED = r"""(?P<q>["'])(?P<v>(?:\\.|(?!(?P=q))[^\\\n])*)(?P=q)|(?P<q2>["'])(?P<rest>[^\n]*)"""
_ASSIGN_EQ = re.compile(
    r"(?i)(?P<pre>\b" + _NAME + r"""["']?\s*=(?!=)\s*)(?:""" + _QUOTED + r"""|(?P<u>[^\s"',;)]+))"""
)
_ASSIGN_COLON = re.compile(r"(?i)(?P<pre>\b" + _NAME + r"""["']?\s*:\s*)(?:""" + _QUOTED + ")")
# 숫자·참거짓처럼 비밀일 수 없는 값은 남긴다(예: max_tokens = 600, -42, 1e3).
_HARMLESS = re.compile(r"(?i)^([+-]?(\d+(\.\d*)?|\.\d+)(e[+-]?\d+)?|true|false|none|null|)$")

# 이메일 앞부분은 글자나 숫자로 시작해야 한다. 그래야 diff 줄 머리의 +/- 표시까지 지우지 않는다.
_EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]*@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


@dataclass
class SafeReport:
    files_total: int = 0
    files_kept: int = 0
    lines_total: int = 0
    lines_kept: int = 0
    masked: dict = field(default_factory=dict)  # {종류: 개수}

    @property
    def truncated(self) -> bool:
        return self.files_kept < self.files_total or self.lines_kept < self.lines_total

    def messages(self) -> list:
        """화면에 보여 줄 안내 문장."""
        msgs = []
        if self.truncated:
            msgs.append(
                f"safe-mode: diff {self.files_total}개 파일·{self.lines_total}줄 중 "
                f"{self.files_kept}개 파일·{self.lines_kept}줄만 전송합니다"
            )
        if self.masked:
            detail = ", ".join(f"{k} {v}개" for k, v in self.masked.items())
            msgs.append(f"safe-mode: 민감정보로 보이는 값을 {MASK}로 가렸습니다({detail})")
        if not msgs:
            msgs.append("safe-mode: 자르거나 가린 내용이 없습니다")
        msgs.append("safe-mode: 알려진 모양만 가리므로, 보내기 전에 직접 확인하세요")
        return msgs


def _split_blocks(diff: str) -> list:
    """diff 글을 파일 하나씩의 묶음(줄 목록)으로 나눈다. 묶음은 `diff --git`으로 시작한다."""
    if not diff:
        return []
    blocks, cur = [], []
    for line in diff.split("\n"):
        if line.startswith("diff --git ") and cur:
            blocks.append(cur)
            cur = []
        cur.append(line)
    blocks.append(cur)
    return blocks


_PREFIX = re.compile(r'^("?)[A-Za-z0-9]/')  # a/ b/ 또는 i/ w/ c/ 같은 경로 앞머리


def _block_key(block: list) -> str:
    """diff 묶음이 어느 파일인지 나타내는 이름. add 전·후에 같은 파일이면 같은 이름이 나온다.

    바뀐 뒤 경로(`+++`)를 쓰고, 삭제면 바뀌기 전 경로(`---`)를 쓴다. 이름만 바꾼 묶음은
    `rename to` 줄을 쓴다. 경로 앞머리(a/, b/, i/, w/ 등)는 Git 설정마다 달라서 뗀다.
    내용 줄이 없는 묶음(바이너리 등)은 첫 줄을 그대로 쓴다.
    """
    plus = minus = rename = None
    for line in block[1:]:
        if line.startswith("@@"):
            break
        if line.startswith("+++ "):
            plus = line[4:]
        elif line.startswith("--- "):
            minus = line[4:]
        elif line.startswith("rename to "):
            rename = line[len("rename to "):]
    if plus and plus != "/dev/null":
        return _PREFIX.sub(r"\1", plus)
    if minus and minus != "/dev/null":
        return _PREFIX.sub(r"\1", minus)
    if rename:
        return rename
    return block[0]


def truncate(staged: str, unstaged: str, max_files: int = MAX_FILES, max_lines: int = MAX_LINES):
    """add 후·add 전 diff를 차례로 보며 모두 합쳐 max_files개 파일, max_lines줄까지만 남긴다.

    같은 파일이 add 후와 add 전 양쪽에 있으면 파일 1개로 센다(_block_key 참고).
    반환: (남은 staged, 남은 unstaged, 전체 파일 수, 남긴 파일 수, 전체 줄 수, 남긴 줄 수)
    """
    all_keys, kept_keys = set(), set()
    budget = max_lines
    lines_total = 0
    results = []
    for diff in (staged, unstaged):
        kept_lines = []
        for block in _split_blocks(diff):
            key = _block_key(block)
            all_keys.add(key)
            lines_total += len(block)
            if key not in kept_keys and len(kept_keys) >= max_files:
                continue
            if budget <= 0:
                continue
            kept_keys.add(key)
            take = block[:budget]
            budget -= len(take)
            kept_lines.extend(take)
        results.append("\n".join(kept_lines))
    return results[0], results[1], len(all_keys), len(kept_keys), lines_total, max_lines - budget


def mask(text: str, counts: dict) -> str:
    """민감정보 모양을 [MASKED]로 바꾸고, 종류별 개수를 counts에 더한다."""

    def add(kind, n):
        if n:
            counts[kind] = counts.get(kind, 0) + n

    for kind, pattern in _TOKEN_PATTERNS:
        text, n = pattern.subn(MASK, text)
        add(kind, n)

    hits = 0

    def assign_repl(m):
        nonlocal hits
        if m.group("v") is not None:          # "값" — 닫는 따옴표까지
            value, masked = m.group("v"), m.group("q") + MASK + m.group("q")
        elif m.group("rest") is not None:     # "값 — 닫는 따옴표 없음, 줄 끝까지
            value, masked = m.group("rest"), m.group("q2") + MASK
        else:                                 # 값 — 따옴표 없음(= 뒤에서만)
            value, masked = m.group("u"), MASK
        # 값 전체가 이미 [MASKED]일 때만 건너뛴다. 일부만 가려졌으면 나머지까지 통째로 가린다.
        if value == MASK or _HARMLESS.match(value):
            return m.group(0)
        hits += 1
        return m.group("pre") + masked

    text = _ASSIGN_EQ.sub(assign_repl, text)
    text = _ASSIGN_COLON.sub(assign_repl, text)
    add("비밀 변수 값", hits)

    text, n = _EMAIL.subn(MASK, text)
    add("이메일", n)
    return text


def apply(changes: GitChanges):
    """AI로 보낼 글 전체(diff, 파일 이름, 브랜치 이름)를 자르고 가린 새 GitChanges를 돌려준다.

    원래 changes는 바꾸지 않는다. 반환: (새 GitChanges, SafeReport)
    """
    staged, unstaged, f_total, f_kept, l_total, l_kept = truncate(
        changes.staged_diff, changes.unstaged_diff
    )
    counts = {}
    safe = replace(
        changes,
        branch=mask(changes.branch, counts),
        files=[(status, mask(path, counts)) for status, path in changes.files],
        # 새 파일 이름은 files에도 있으므로 개수를 두 번 세지 않는다.
        new_files=[mask(path, {}) for path in changes.new_files],
        staged_diff=mask(staged, counts),
        unstaged_diff=mask(unstaged, counts),
    )
    report = SafeReport(f_total, f_kept, l_total, l_kept, counts)
    return safe, report
