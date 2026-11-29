"""Git 변경 사항 수집 (git status / git diff 만 사용).

이 모듈은 'Git에서 데이터를 가져오는 일'만 담당한다.
AI 호출, 프롬프트, 출력 포맷팅은 전혀 알지 못한다. (관심사 분리)
"""
import subprocess


class GitError(Exception):
    """Git 실행 실패 (git 미설치, Git 저장소 아님 등)."""


def _run(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        raise GitError("git 명령을 찾을 수 없습니다. Git이 설치되어 있는지 확인하세요.")
    if result.returncode != 0:
        msg = result.stderr.strip() or "알 수 없는 git 오류"
        raise GitError(f"git {' '.join(args)} 실패: {msg}")
    return result.stdout


def get_status() -> str:
    """`git status --short --branch` 원문. 첫 줄은 브랜치 정보(## ...)."""
    return _run(["status", "--short", "--branch"])


def parse_status(raw: str) -> tuple[str, list[str]]:
    """status 원문을 (브랜치명, 변경 파일 줄 목록)으로 분리한다."""
    branch = "(알 수 없음)"
    files: list[str] = []
    for line in raw.splitlines():
        if line.startswith("## "):
            info = line[3:]
            if info.startswith("No commits yet on "):
                branch = info.removeprefix("No commits yet on ")
            else:
                branch = info.split("...")[0]
        elif line.strip():
            files.append(line)
    return branch, files


def get_diff() -> str:
    """스테이징된 변경(--staged) + 아직 스테이징되지 않은 변경을 합친 diff."""
    staged = _run(["diff", "--staged"])
    unstaged = _run(["diff"])
    return (staged + ("\n" if staged and unstaged else "") + unstaged).strip("\n")
