"""AI API 호출(REST).

호출 함수는 generate() 하나다. 회사·모델·주소를 바꿀 때는 이 파일만 고치면 된다.
Git도 화면 출력도 모른다. 실패하면 이유를 담은 AIError를 던지고, 빈 값으로 성공한 척하지 않는다.
"""

import http.client
import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass

# D5: 코디세이 키로 Claude Haiku 4.5를 Anthropic 방식(/v1/messages)으로 부른다.
API_URL = "https://copa.codyssey.kr/v1/messages"
# 2026-10-21 버전부터는 temperature를 거부하므로, temperature를 받는 버전을 쓴다.
ANTHROPIC_VERSION = "2023-06-01"
API_KEY_ENV = "AI_API_KEY"

DEFAULT_MODEL = "claude-haiku-4"
DEFAULT_TEMPERATURE = 0.2   # D6: 형식을 지켜야 하는 글이라 매번 비슷하게 나오는 낮은 값
DEFAULT_MAX_TOKENS = 1000   # D6: 실제로 본 가장 긴 답(PR 749토큰)보다 넉넉하되, 초안이 길게 새지 않을 만큼
TIMEOUT_SECONDS = 30        # D17: 이 시간이 지나면 멈춘 것처럼 보이지 않게 끝낸다(자동 재시도 없음)


class AIError(Exception):
    """AI 호출 실패. 메시지에 원인을 담는다."""


@dataclass
class AIResult:
    text: str
    stop_reason: str
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def truncated(self) -> bool:
        """답이 중간에 잘렸는가(D7: 잘린 글도 숨기지 않고 보여 준다).

        - max_tokens: 출력 상한(--max-tokens)에 닿음
        - model_context_window_exceeded: 입력+출력이 모델의 컨텍스트 창에 닿음
          (Claude 4.5 이후 모델은 입력+max_tokens가 창을 넘어도 요청을 받고, 생성 중 창이 차면 이 이유로 멈춘다)
        """
        return self.stop_reason in ("max_tokens", "model_context_window_exceeded")

    @property
    def context_exceeded(self) -> bool:
        return self.stop_reason == "model_context_window_exceeded"


def get_api_key() -> str:
    """환경변수에서 키를 읽는다. 없으면 호출 전에 알기 쉬운 말로 멈춘다(E03)."""
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key:
        raise AIError(
            f"{API_KEY_ENV} 환경변수가 설정되지 않았습니다.\n"
            f'예) export {API_KEY_ENV}="YOUR_KEY"'
        )
    return key


def _error_detail(body: bytes, key: str) -> str:
    """오류 응답 본문에서 사람이 읽을 이유만 꺼낸다(Anthropic 형식, 코디세이 형식 모두).

    서버가 오류 글에 키를 되돌려 보내도 화면에 찍히지 않게, 길이를 자르기 전에 먼저 가린다.
    """
    raw = body.decode("utf-8", errors="replace").replace(key, "[MASKED]")
    try:
        data = json.loads(raw)
    except ValueError:
        return raw.strip()[:200]
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict) and err.get("message"):
            return str(err["message"])[:200]
        if data.get("retMsg"):
            return str(data["retMsg"])[:200]
        if data.get("message"):
            return str(data["message"])[:200]
    return str(data)[:200]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """다른 주소로 옮기라는 응답(3xx)을 따라가지 않는다.

    따라가면 요청이 한 번 더 나가고(호출 횟수가 틀어짐), 키가 든 헤더가 다른 서버로 갈 수 있다.
    None을 돌려주면 urllib이 3xx를 HTTPError로 던진다.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _read_error_body(e: urllib.error.HTTPError) -> bytes:
    try:
        return e.read()
    except (OSError, http.client.HTTPException) as read_error:
        return f"(오류 본문을 읽지 못함: {read_error})".encode("utf-8")


def _http_error_message(status: int, detail: str) -> str:
    if 300 <= status < 400:
        return f"예상하지 못한 이동 응답({status}): 주소를 확인하세요. 키 보호를 위해 따라가지 않았습니다"
    if status in (401, 403):
        return f"인증 실패({status}): API Key를 확인하세요. 서버 응답: {detail}"
    if status == 404:
        return f"주소 또는 모델을 찾을 수 없습니다(404): --model 값을 확인하세요. 서버 응답: {detail}"
    if status == 429:
        return f"호출 한도를 넘었습니다(429): 잠시 뒤 다시 실행하세요. 서버 응답: {detail}"
    if status == 400:
        return f"잘못된 요청(400): 옵션 값이나 입력 길이를 확인하세요(diff가 너무 크면 --safe-mode). 서버 응답: {detail}"
    if status >= 500:
        return f"AI 서버 오류({status}): 잠시 뒤 다시 실행하세요. 서버 응답: {detail}"
    return f"API 호출 실패({status}): {detail}"


def generate(
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    api_key: str = None,
    url: str = None,
    timeout: float = None,
) -> AIResult:
    """요청을 만들어 1번 보내고, 응답에서 글을 꺼낸다. url·timeout을 비우면 위 상수를 쓴다."""
    key = api_key or get_api_key()
    url = url or API_URL
    timeout = timeout or TIMEOUT_SECONDS
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "content-type": "application/json",
            "x-api-key": key,
            "anthropic-version": ANTHROPIC_VERSION,
        },
    )

    try:
        with _OPENER.open(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as e:
        raise AIError(_http_error_message(e.code, _error_detail(_read_error_body(e), key)))
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise AIError(f"응답 시간 초과({timeout:g}초)")
        raise AIError(f"네트워크 오류: 인터넷 연결을 확인하세요. 원인: {e.reason}")
    except (socket.timeout, TimeoutError):
        raise AIError(f"응답 시간 초과({timeout:g}초)")
    except (OSError, http.client.HTTPException) as e:
        # 응답을 받다가 연결이 끊긴 경우(IncompleteRead, ConnectionReset 등)
        raise AIError(f"네트워크 오류: 응답을 끝까지 받지 못했습니다. 원인: {e!r}")

    try:
        data = json.loads(body.decode("utf-8"))
    except ValueError:
        raise AIError("AI 응답을 읽을 수 없습니다(JSON 형식이 아님)")
    if not isinstance(data, dict):
        raise AIError("AI 응답 형식이 예상과 다릅니다(JSON 객체가 아님)")

    stop_reason = data.get("stop_reason") or ""
    # D16: 거절과 빈 답은 성공으로 처리하지 않는다. 똑같이 다시 보내도 나아지지 않아 재생성하지 않는다.
    if stop_reason == "refusal":
        raise AIError("AI가 요청을 거절했습니다(refusal). diff 내용을 확인하세요")
    blocks = data.get("content")
    if not isinstance(blocks, list):
        raise AIError("AI 응답 형식이 예상과 다릅니다(content가 목록이 아님)")
    text = "".join(
        b["text"] for b in blocks
        if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
    )
    if not text.strip():
        raise AIError(f"AI가 빈 답을 보냈습니다(stop_reason={stop_reason or '없음'})")

    usage = data.get("usage")
    usage = usage if isinstance(usage, dict) else {}

    def _count(name):
        value = usage.get(name)
        return value if isinstance(value, int) else 0

    return AIResult(
        text=text.strip(),
        stop_reason=stop_reason,
        input_tokens=_count("input_tokens"),
        output_tokens=_count("output_tokens"),
    )
