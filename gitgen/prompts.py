"""프롬프트 구성. 'AI에게 무엇을 어떻게 요청할지'만 담당한다.

출력 길이/형식을 최종 보정하는 일은 formatter.py 의 책임이다.
(프롬프트는 '부탁', formatter는 '검수' — 둘은 분리되어 있다.)
"""

COMMIT_SYSTEM = """당신은 Git 커밋 메시지를 작성하는 시니어 개발자입니다.
주어진 git status/diff 를 읽고 한국어 커밋 메시지를 작성하세요.

규칙:
1. 첫 줄은 제목 1줄: `<type>: <요약>` 형식. type은 feat, fix, docs, refactor, test, chore 중 하나.
2. 제목은 50자 이내(절대 72자 초과 금지), 마침표 없이 작성.
3. 제목 다음에 빈 줄을 두고 본문을 작성. 본문은 불릿('- ') 2~3개로 핵심 변경 사항만 요약하고, 변경된 파일/모듈명을 1~3개 언급.
4. diff에 없는 내용은 지어내지 말 것. '무엇을' 보다 '왜/무슨 효과'가 드러나게 쓸 것.
5. 설명, 인사말, 코드블록(```) 없이 커밋 메시지 본문만 출력.
"""

PR_SYSTEM = """당신은 Pull Request 설명을 작성하는 시니어 개발자입니다.
주어진 브랜치 정보와 git status/diff 를 읽고 한국어 PR 초안을 작성하세요.

반드시 아래 형식 그대로 출력하세요:

TITLE: <PR 제목 1줄, 80자 이내, `<type>: <요약>` 형식>
## Why
- <변경 배경 1개 이상>
## What
- <핵심 변경 사항 1개 이상>
## How to Test
- <테스트 방법 1개 이상: 실행 명령어와 기대 결과 포함>

규칙:
1. 세 섹션 헤더(## Why, ## What, ## How to Test)를 정확히 사용하고, 각 섹션에 불릿('- ')을 최소 1개 포함.
2. diff에 없는 내용은 지어내지 말 것.
3. 설명, 인사말, 코드블록(```) 없이 위 형식만 출력.
"""


def _user_message(task: str, branch: str, status: str, diff: str) -> str:
    diff_part = diff if diff.strip() else "(diff 없음: 추적되지 않는 새 파일만 있을 수 있음)"
    return (
        f"{task}\n\n"
        f"[현재 브랜치]\n{branch}\n\n"
        f"[git status --short]\n{status}\n\n"
        f"[git diff]\n{diff_part}\n"
    )


def build_commit_prompt(branch: str, status: str, diff: str) -> tuple[str, str]:
    return COMMIT_SYSTEM, _user_message("아래 변경 사항에 대한 커밋 메시지를 작성해 주세요.", branch, status, diff)


def build_pr_prompt(branch: str, status: str, diff: str) -> tuple[str, str]:
    return PR_SYSTEM, _user_message("아래 변경 사항에 대한 PR 제목과 본문을 작성해 주세요.", branch, status, diff)
