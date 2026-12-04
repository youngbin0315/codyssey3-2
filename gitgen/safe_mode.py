"""안전 모드: AI에 보내기 전에 diff에서 민감정보를 가린다.

(A) 정규표현식 기반 마스킹  +  (B) 전송량 제한(최대 파일 수 / 최대 줄 수)
둘 다 구현했다. 규칙은 아래 상수에서 쉽게 추가/수정할 수 있다.
"""
import re

DEFAULT_MAX_FILES = 10
DEFAULT_MAX_LINES = 200

# (규칙 이름, 정규식, 치환 문자열)
MASK_RULES: list[tuple[str, re.Pattern, str]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[MASKED_PRIVATE_KEY]"),
    ("anthropic/openai-key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "[MASKED_API_KEY]"),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "[MASKED_GITHUB_TOKEN]"),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[MASKED_AWS_KEY]"),
    ("bearer-token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer [MASKED_TOKEN]"),
    # 따옴표로 감싼 비밀값 리터럴만 마스킹한다. (api_key: str 같은 코드 식별자는 건드리지 않음)
    ("key=value secret", re.compile(r"""(?i)\b(api[_-]?key|secret|token|passwd|password)(["']?\s*[:=]\s*)(["'])[^"'\s]{6,}\3"""), r"\1\2\3[MASKED_SECRET]\3"),
    # .env 스타일: API_KEY=abcdef123456 (따옴표 없음, 대문자 변수명)
    ("env-style secret", re.compile(r"""(?m)^([+\- ]?\s*(?:export\s+)?[A-Z0-9_]*(?:API_?KEY|SECRET|TOKEN|PASSWORD|PASSWD)[A-Z0-9_]*\s*=\s*)[^\s"'#]{8,}"""), r"\1[MASKED_SECRET]"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[MASKED_EMAIL]"),
    ("phone-kr", re.compile(r"\b01[016789][-\s]?\d{3,4}[-\s]?\d{4}\b"), "[MASKED_PHONE]"),
]

# 내용 자체를 보내지 않을 민감 파일 패턴
SENSITIVE_FILE = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|id_rsa|id_ed25519|credentials(\.json)?)$")


def mask_text(text: str) -> tuple[str, dict[str, int]]:
    """규칙별로 마스킹하고, 규칙별 치환 횟수를 함께 돌려준다."""
    counts: dict[str, int] = {}
    for name, pattern, repl in MASK_RULES:
        text, n = pattern.subn(repl, text)
        if n:
            counts[name] = n
    return text, counts


def _split_files(diff: str) -> list[str]:
    parts = re.split(r"(?m)^(?=diff --git )", diff)
    return [p for p in parts if p.strip()]


def _file_name(block: str) -> str:
    m = re.match(r"diff --git a/(.+?) b/(.+)", block)
    return m.group(2) if m else ""


def apply_safe_mode(diff: str, max_files: int = DEFAULT_MAX_FILES, max_lines: int = DEFAULT_MAX_LINES) -> tuple[str, dict]:
    """민감 파일 제외 → 파일/줄 수 제한 → 정규식 마스킹 순서로 적용한다."""
    blocks = _split_files(diff)
    report = {"total_files": len(blocks), "sent_files": 0, "excluded_files": [], "truncated": False, "masked": {}}

    kept: list[str] = []
    used_lines = 0
    for block in blocks:
        name = _file_name(block)
        if SENSITIVE_FILE.search(name):
            report["excluded_files"].append(name)
            kept.append(f"diff --git a/{name} b/{name}\n[민감 파일: 내용 제외]\n")
            continue
        if len(kept) >= max_files or used_lines >= max_lines:
            report["truncated"] = True
            break
        lines = block.splitlines()
        remain = max_lines - used_lines
        if len(lines) > remain:
            lines = lines[:remain] + ["[... 이하 diff 생략 ...]"]
            report["truncated"] = True
        used_lines += len(lines)
        kept.append("\n".join(lines) + "\n")
        report["sent_files"] += 1

    result, counts = mask_text("".join(kept))
    report["masked"] = counts
    return result.strip("\n"), report