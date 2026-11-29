"""AI 출력의 파싱 · 검증 · 후처리 · 화면 출력.

선택한 방식: '후처리'.
재생성은 API를 또 호출해 비용/시간이 늘고 결과도 보장되지 않는다.
후처리는 호출 1회로 끝나고 규칙(길이/섹션/불릿)을 확실히 보장할 수 있다.
"""
import re

COMMIT_TITLE_RECOMMENDED = 50
COMMIT_TITLE_MAX = 72
PR_TITLE_MAX = 80
PR_SECTIONS = ["Why", "What", "How to Test"]
PLACEHOLDER = "- (내용 없음: 직접 보완해 주세요)"


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n", "", text)
    text = re.sub(r"\n```$", "", text)
    return text.strip()


def _truncate(title: str, limit: int) -> str:
    return title if len(title) <= limit else title[: limit - 1].rstrip() + "…"


def _is_bullet(line: str) -> bool:
    return line.lstrip().startswith(("- ", "* "))


# ---------------------------------------------------------------- 커밋
def format_commit(raw: str) -> tuple[str, list[str]]:
    """커밋 메시지를 검증/보정하고 (최종 텍스트, 보정 내역)을 돌려준다."""
    notes: list[str] = []
    lines = _strip_fences(raw).splitlines()
    lines = [l.rstrip() for l in lines]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return "", ["빈 결과입니다."]

    title = lines[0].strip().removeprefix("TITLE:").strip()
    if len(title) > COMMIT_TITLE_MAX:
        title = _truncate(title, COMMIT_TITLE_MAX)
        notes.append(f"제목이 {COMMIT_TITLE_MAX}자를 넘어 잘랐습니다.")
    elif len(title) > COMMIT_TITLE_RECOMMENDED:
        notes.append(f"제목이 {len(title)}자입니다. ({COMMIT_TITLE_RECOMMENDED}자 이내 권장)")

    body = "\n".join(lines[1:]).strip()
    if body and not any(_is_bullet(l) for l in body.splitlines()):
        notes.append("본문에 불릿 요약이 없습니다. 직접 확인해 주세요.")
    return (title + ("\n\n" + body if body else "")), notes


# ---------------------------------------------------------------- PR
def _split_sections(body: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in body.splitlines():
        m = re.match(r"^#{1,6}\s*(.+?)\s*$", line)
        if m:
            name = next((s for s in PR_SECTIONS if s.lower() == m.group(1).lower()), None)
            current = name
            if name:
                sections.setdefault(name, [])
            continue
        if current and line.strip():
            sections[current].append(line.rstrip())
    return sections


def format_pr(raw: str) -> tuple[str, str, list[str]]:
    """PR을 (제목, 본문, 보정 내역)으로 돌려준다. 섹션/불릿이 없으면 보충한다."""
    notes: list[str] = []
    text = _strip_fences(raw)
    lines = text.splitlines()

    title = ""
    rest = lines
    for i, line in enumerate(lines):
        if line.strip():
            title = line.strip().removeprefix("TITLE:").strip()
            rest = lines[i + 1 :]
            break
    if not title:
        title = "(제목 없음: 직접 작성해 주세요)"
        notes.append("PR 제목을 찾지 못했습니다.")
    if len(title) > PR_TITLE_MAX:
        title = _truncate(title, PR_TITLE_MAX)
        notes.append(f"PR 제목이 {PR_TITLE_MAX}자를 넘어 잘랐습니다.")

    body_text = "\n".join(l for l in rest if l.strip() != "BODY:")
    sections = _split_sections(body_text)
    out: list[str] = []
    for name in PR_SECTIONS:
        content = sections.get(name)
        if content is None:
            notes.append(f"'{name}' 섹션이 없어 추가했습니다.")
            content = []
        if not any(_is_bullet(l) for l in content):
            if content:
                content = [("- " + l.strip()) for l in content]
                notes.append(f"'{name}' 섹션의 문장을 불릿으로 바꿨습니다.")
            else:
                content = [PLACEHOLDER]
                notes.append(f"'{name}' 섹션에 불릿이 없어 자리표시자를 넣었습니다.")
        out.append(f"## {name}\n" + "\n".join(content))
    return title, "\n\n".join(out), notes


# ---------------------------------------------------------------- 출력
def render_commit(message: str) -> str:
    return f"--- Commit Message ---\n{message}\n----------------------"


def render_pr(title: str, body: str) -> str:
    return f"--- PR Title ---\n{title}\n\n--- PR Body ---\n{body}\n----------------------"
