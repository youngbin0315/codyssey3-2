#!/usr/bin/env python3
"""AI 기반 Git 커밋/PR 자동 생성기 (CLI).

사용:
    python main.py commit
    python main.py pr --temperature 0.7 --max-tokens 800
"""
import argparse
import sys

from gitgen import ai_client, formatter, git_utils, prompts, safe_mode


def info(msg: str) -> None:
    print(f"[INFO] {msg}")


def error(msg: str) -> None:
    print(f"[ERROR] {msg}", file=sys.stderr)


def temperature_type(value: str) -> float:
    f = float(value)
    if not 0.0 <= f <= 1.0:
        raise argparse.ArgumentTypeError("temperature 는 0.0 ~ 1.0 사이여야 합니다.")
    return f


def positive_int(value: str) -> int:
    i = int(value)
    if i <= 0:
        raise argparse.ArgumentTypeError("1 이상의 정수여야 합니다.")
    return i


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--model", default=ai_client.DEFAULT_MODEL, help=f"사용할 모델 (기본: {ai_client.DEFAULT_MODEL})")
    common.add_argument("--temperature", type=temperature_type, default=0.3, help="창의성/무작위성 0.0~1.0 (기본: 0.3)")
    common.add_argument("--max-tokens", type=positive_int, default=1024, help="응답 최대 토큰 수 (기본: 1024)")
    common.add_argument("--safe-mode", action="store_true", help="민감정보 마스킹 + diff 전송량 제한")
    common.add_argument("--max-files", type=positive_int, default=safe_mode.DEFAULT_MAX_FILES, help="safe-mode: 최대 전송 파일 수 (기본: 10)")
    common.add_argument("--max-lines", type=positive_int, default=safe_mode.DEFAULT_MAX_LINES, help="safe-mode: 최대 전송 줄 수 (기본: 200)")
    common.add_argument("--dry-run", action="store_true", help="API를 호출하지 않고 AI에 보낼 프롬프트만 출력")

    parser = argparse.ArgumentParser(description="Git 변경 사항으로 커밋 메시지/PR 초안을 생성합니다.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("commit", parents=[common], help="커밋 메시지 생성")
    sub.add_parser("pr", parents=[common], help="PR 제목/본문 생성")
    return parser


def run(args: argparse.Namespace) -> int:
    # 1) Git 변경 사항 수집
    status_raw = git_utils.get_status()
    branch, changed = git_utils.parse_status(status_raw)
    if not changed:
        info("변경 사항이 없습니다. 생성하지 않고 종료합니다.")
        return 0
    info(f"Git status 수집 완료: {len(changed)}개 파일 변경 감지")
    if args.command == "pr":
        info(f"현재 브랜치: {branch}")

    diff = git_utils.get_diff()
    info(f"Git diff 수집 완료: {len(diff.splitlines())}줄")

    status_short = "\n".join(changed)
    if args.safe_mode:
        diff, rep = safe_mode.apply_safe_mode(diff, args.max_files, args.max_lines)
        info(f"[SAFE MODE] 전송 파일 {rep['sent_files']}/{rep['total_files']}개, "
             f"{len(diff.splitlines())}줄, 마스킹 {sum(rep['masked'].values())}건 {rep['masked'] or ''}")
        if rep["excluded_files"]:
            info(f"[SAFE MODE] 민감 파일 내용 제외: {', '.join(rep['excluded_files'])}")
        if rep["truncated"]:
            info("[SAFE MODE] 제한 초과로 diff 일부만 전송합니다.")
        status_short, _ = safe_mode.mask_text(status_short)

    # 2) 프롬프트 구성
    build = prompts.build_commit_prompt if args.command == "commit" else prompts.build_pr_prompt
    system, user = build(branch, status_short, diff)

    if args.dry_run:
        print("=== SYSTEM ===\n" + system + "\n=== USER ===\n" + user)
        info("--dry-run: API를 호출하지 않았습니다. (API 호출 0회)")
        return 0

    # 3) AI API 호출 (1회)
    api_key = ai_client.get_api_key()
    info(f"AI API 요청 중... ({ai_client.describe_endpoint()}, 모델: {args.model})")
    raw, stop_reason = ai_client.generate(
        system, user,
        api_key=api_key, model=args.model,
        temperature=args.temperature, max_tokens=args.max_tokens,
    )
    info("AI API 호출 횟수: 1회")
    if stop_reason == "max_tokens":
        info("경고: max_tokens 한도에서 응답이 잘렸을 수 있습니다. --max-tokens 값을 늘려 보세요.")

    # 4) 검증/후처리 후 출력
    if args.command == "commit":
        message, notes = formatter.format_commit(raw)
        print("[DONE] 커밋 메시지 생성 완료\n")
        print(formatter.render_commit(message))
    else:
        title, body, notes = formatter.format_pr(raw)
        print("[DONE] PR 초안 생성 완료\n")
        print(formatter.render_pr(title, body))
    for n in notes:
        info(f"[검증] {n}")
    info("생성 결과는 초안입니다. 반드시 검토 후 사용하세요.")
    return 0


def main() -> int:
    args = build_parser().parse_args()
    try:
        return run(args)
    except (git_utils.GitError, ai_client.AIError) as e:
        error(str(e))
        return 1
    except KeyboardInterrupt:
        error("사용자가 중단했습니다.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
