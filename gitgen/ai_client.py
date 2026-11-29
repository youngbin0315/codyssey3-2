"""AI API 호출 (REST). 표준 라이브러리 urllib 만 사용하므로 pip 설치가 필요 없다.

기본값은 Anthropic Messages API 이다. 다른 서버(교육장 제공 API 등)를 쓰려면
환경변수로 주소와 형식을 바꿀 수 있다.

    AI_API_URL     요청 주소 (예: https://.../v1/chat/completions)
    AI_API_FORMAT  anthropic | openai  (생략하면 주소로 자동 판별)
    AI_MODEL       --model 옵션의 기본값
"""
import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = os.environ.get("AI_MODEL", "claude-sonnet-4-6")
API_VERSION = "2023-06-01"


class AIError(Exception):
    """API 키 누락, 인증/네트워크/응답 오류 등."""


def get_api_key() -> str:
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        raise AIError('AI_API_KEY 환경변수가 설정되지 않았습니다.\n예) export AI_API_KEY="YOUR_KEY"')
    return key


def _http_error_message(code: int, body: str) -> str:
    hints = {
        400: "요청 형식이 잘못되었습니다(모델명/파라미터 확인).",
        401: "인증 실패: AI_API_KEY 값이 올바른지 확인하세요.",
        403: "권한이 없습니다: 키의 권한/모델 접근 여부를 확인하세요.",
        404: "주소 또는 모델을 찾을 수 없습니다(--model, AI_API_URL 확인).",
        429: "요청 한도를 초과했습니다. 잠시 후 다시 시도하세요.",
    }
    hint = hints.get(code, "서버 오류일 수 있습니다. 잠시 후 다시 시도하세요." if code >= 500 else "")
    detail = body.strip()[:300]
    return f"API 오류(HTTP {code}): {hint}\n  서버 응답: {detail}"


def get_api_url() -> str:
    """AI_API_URL 을 읽는다. 호스트 주소만 적은 경우 /v1/messages 를 자동으로 붙인다."""
    url = os.environ.get("AI_API_URL", "").strip().strip('"').strip("'")
    if not url:
        return DEFAULT_API_URL
    parsed = urllib.parse.urlparse(url)
    if parsed.path in ("", "/"):
        url = url.rstrip("/") + "/v1/messages"
    elif parsed.path.rstrip("/").endswith("/v1"):
        url = url.rstrip("/") + "/messages"
    return url


def describe_endpoint() -> str:
    """로그용: 요청이 어디로 가는지(키는 절대 포함하지 않음)."""
    parsed = urllib.parse.urlparse(get_api_url())
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _detect_format(url: str) -> str:
    fmt = os.environ.get("AI_API_FORMAT", "").strip().lower()
    if fmt in ("anthropic", "openai"):
        return fmt
    return "openai" if "chat/completions" in url else "anthropic"


def _build_request(fmt: str, system: str, user: str, api_key: str, model: str, temperature: float, max_tokens: int) -> tuple[dict, dict]:
    """(헤더, 본문)을 형식에 맞게 만든다."""
    if fmt == "openai":
        headers = {"content-type": "application/json", "authorization": f"Bearer {api_key}"}
        payload = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
    else:
        headers = {"content-type": "application/json", "x-api-key": api_key, "anthropic-version": API_VERSION}
        if os.environ.get("AI_API_URL"):
            # 교육장 같은 중계 서버는 Bearer 방식 인증을 쓰는 경우가 있어 함께 보낸다.
            headers["authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
    return headers, payload


def _parse_response(fmt: str, data: dict) -> tuple[str, str | None]:
    """응답 JSON에서 (텍스트, 잘림 여부 표시)를 꺼낸다. 잘렸으면 stop_reason 이 'max_tokens'."""
    try:
        if fmt == "openai":
            choice = data["choices"][0]
            text = choice["message"]["content"] or ""
            stop = "max_tokens" if choice.get("finish_reason") == "length" else choice.get("finish_reason")
        else:
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            stop = data.get("stop_reason")
    except (KeyError, IndexError, TypeError):
        raise AIError(f"예상하지 못한 응답 형식입니다: {json.dumps(data, ensure_ascii=False)[:300]}")
    return text, stop


def generate(system: str, user: str, *, api_key: str, model: str, temperature: float, max_tokens: int, timeout: int = 60) -> tuple[str, str | None]:
    """AI에게 1회 요청하고 (생성 텍스트, stop_reason)을 돌려준다."""
    url = get_api_url()
    fmt = _detect_format(url)
    headers, payload = _build_request(fmt, system, user, api_key, model, temperature, max_tokens)
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:  # URLError 보다 먼저 처리해야 한다
        raise AIError(_http_error_message(e.code, e.read().decode("utf-8", errors="replace")))
    except urllib.error.URLError as e:
        raise AIError(f"네트워크 오류: 서버에 연결할 수 없습니다. ({e.reason})")
    except (socket.timeout, TimeoutError):
        raise AIError(f"요청 시간 초과({timeout}초). 네트워크 상태를 확인하세요.")
    except json.JSONDecodeError:
        raise AIError("응답을 JSON으로 해석할 수 없습니다.")

    text, stop = _parse_response(fmt, data)
    if not text.strip():
        raise AIError("AI가 빈 응답을 반환했습니다.")
    return text, stop