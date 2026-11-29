"""AI API 호출 (REST). 표준 라이브러리 urllib 만 사용하므로 pip 설치가 필요 없다.

기본값은 Anthropic Messages API 이다. 다른 서버/프록시를 쓰려면
환경변수 AI_API_URL 로 주소를 바꿀 수 있다.
"""
import json
import os
import socket
import urllib.error
import urllib.request

DEFAULT_API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-4-6"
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


def generate(system: str, user: str, *, api_key: str, model: str, temperature: float, max_tokens: int, timeout: int = 60) -> tuple[str, str | None]:
    """AI에게 1회 요청하고 (생성 텍스트, stop_reason)을 돌려준다."""
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    req = urllib.request.Request(
        os.environ.get("AI_API_URL", DEFAULT_API_URL),
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": API_VERSION,
        },
        method="POST",
    )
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

    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    if not text.strip():
        raise AIError("AI가 빈 응답을 반환했습니다.")
    return text, data.get("stop_reason")
