# AI Git 커밋/PR 자동 생성기

Git 변경 사항(`git status`, `git diff`)을 AI API에 전달해 **커밋 메시지**와 **PR 제목/본문 초안**을 터미널에 출력하는 Python CLI 도구입니다.

AI API 연동의 핵심은 "어떤 입력을 주느냐"입니다. 이 프로젝트는 단순 API 호출이 아니라 **프롬프트와 파라미터를 설계하고, 결과물을 검증/다듬는 것**까지 하나의 흐름으로 구현합니다.

- Python 3.10 이상, **외부 라이브러리 설치 불필요**(표준 라이브러리만 사용)
- 초안 텍스트 출력까지만 수행합니다. `git push`, GitHub PR 자동 생성은 하지 않습니다.
- 생성 결과는 정답이 아니라 **초안**입니다. 반드시 검토 후 적용하세요.

---

## 1. 설치

```bash
git clone <내 리포지토리 주소>
cd codyssey3-2
python --version   # 3.10 이상 확인
```

## 2. API Key 환경변수 설정

API Key는 코드에 넣지 않고 **환경변수로만** 관리합니다.

```bash
# macOS / Linux
export AI_API_KEY="YOUR_KEY"

# Windows PowerShell
$env:AI_API_KEY="YOUR_KEY"
```

| 환경변수 | 필수 | 설명 |
|---|---|---|
| `AI_API_KEY` | 필수 | AI API 인증 키 |
| `AI_API_URL` | 선택 | API 주소 변경 (기본: Anthropic Messages API) |

## 3. 사용법

**Git이 초기화된 프로젝트 루트**에서 실행합니다.

```bash
python main.py commit     # 커밋 메시지 생성
python main.py pr         # PR 제목/본문 생성
```

### 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` | `claude-sonnet-4-6` | 사용할 모델 |
| `--temperature` | `0.3` | 0.0~1.0. 낮을수록 일관적, 높을수록 다양함 |
| `--max-tokens` | `1024` | 응답 최대 길이(토큰) |
| `--safe-mode` | 꺼짐 | 민감정보 마스킹 + diff 전송량 제한 |
| `--max-files` / `--max-lines` | `10` / `200` | safe-mode 전송 한도 |
| `--dry-run` | 꺼짐 | API 호출 없이 AI에 보낼 프롬프트만 출력 |

```bash
# 파라미터를 바꿔 결과 차이 비교
python main.py commit --temperature 0.0 --max-tokens 300
python main.py pr --temperature 0.8 --max-tokens 1500

# 민감정보가 걱정될 때
python main.py commit --safe-mode
```

---

## 4. 출력 예시

### 커밋 메시지

```
$ python main.py commit
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 128줄
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[DONE] 커밋 메시지 생성 완료

--- Commit Message ---
feat: Git 변경 사항 기반 커밋 메시지 자동 생성 기능 추가

- git diff 결과를 수집해 AI 입력 컨텍스트로 전달하도록 구현
- 커밋 메시지 템플릿(feat/fix 등) 생성 규칙 적용
- API Key 미설정 시 안내 메시지 및 에러 처리 개선
----------------------
```

### PR 제목/본문

```
$ python main.py pr
[INFO] 현재 브랜치: feature/commit-pr-generator
[INFO] AI API 요청 중...
[DONE] PR 초안 생성 완료

--- PR Title ---
feat: 커밋/PR 자동 생성 기능 추가

--- PR Body ---
## Why
- 팀 협업 시 커밋 메시지와 PR 설명 작성에 시간이 소요되어 자동 생성 도구가 필요했습니다.
- Git 변경 사항을 기반으로 일관된 형식의 요약 텍스트를 생성해 리뷰 효율을 높이고자 했습니다.

## What
- git status, git diff 결과를 수집해 AI 입력 컨텍스트로 전달하는 로직 추가
- 커밋 메시지 자동 생성 기능(python main.py commit) 구현
- PR 제목/본문 자동 생성 기능(python main.py pr) 및 템플릿 적용
- API Key 누락/요청 실패 시 에러 메시지 및 예외 처리 개선

## How to Test
- 환경변수 설정: export AI_API_KEY="YOUR_KEY"
- 커밋 메시지 생성: python main.py commit
- PR 초안 생성: python main.py pr
- 결과로 출력된 PR 본문이 Why/What/How to Test 구조와 길이 규칙을 만족하는지 확인
----------------------
```

### 오류 / 예외 상황

```
$ python main.py commit        # API Key 미설정
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
예) export AI_API_KEY="YOUR_KEY"

$ python main.py commit        # 변경 사항 없음
[INFO] 변경 사항이 없습니다. 생성하지 않고 종료합니다.
```

> 변경 사항 확인이 API Key 확인보다 먼저 일어납니다. Key 오류를 확인하려면 파일을 하나 수정한 뒤 실행하세요.

---

## 5. 출력 검증 규칙

AI가 규칙을 어길 수 있으므로, 출력 전에 **후처리**로 보정하고 보정 내역을 `[INFO] [검증]`으로 알려줍니다. (API를 다시 호출하지 않아 비용이 늘지 않습니다.)

| 대상 | 규칙 | 위반 시 |
|---|---|---|
| 커밋 제목 | 50자 이내 권장, 최대 72자 | 50자 초과 시 안내, 72자 초과 시 잘라냄 |
| PR 제목 | 최대 80자 | 잘라냄 |
| PR 본문 | `Why` / `What` / `How to Test` 섹션 필수 | 없는 섹션 추가 |
| 각 PR 섹션 | 불릿 최소 1개 | 문장을 불릿으로 변환하거나 자리표시자 삽입 |

---

## 6. 주의사항 (운영 관점)

### 민감정보 (`--safe-mode`)
`git diff`에는 API Key, 비밀번호, 이메일 같은 민감정보가 섞여 있을 수 있고, 이 내용은 외부 AI 서버로 전송됩니다. 민감한 변경이 있을 때는 `--safe-mode`를 사용하세요.

- **(A) 마스킹**: API Key(`sk-...`, `ghp_...`, `AKIA...`), Bearer 토큰, `password=`/`secret=` 값, 이메일, 휴대폰 번호, 개인키 블록을 `[MASKED_...]`로 치환
- **(B) 전송 제한**: 기본 최대 10개 파일 / 200줄 (`--max-files`, `--max-lines`로 조정)
- `.env`, `*.pem`, `id_rsa` 등 민감 파일은 내용을 보내지 않음
- 마스킹은 완벽하지 않습니다. 확신이 없다면 `--dry-run`으로 전송 내용을 먼저 확인하세요.

### 비용 / 요청 횟수
- `commit`, `pr` 명령은 **실행 1회당 API를 정확히 1번만** 호출하며, 로그에 호출 횟수를 출력합니다.
- diff가 클수록 입력 토큰이 늘어 비용이 증가합니다. 큰 변경은 나눠서 커밋하거나 `--safe-mode`로 전송량을 제한하세요.
- `--max-tokens`를 필요 이상으로 크게 잡지 마세요.

### 기타
- `git diff`는 스테이징된 변경과 아직 스테이징되지 않은 변경을 모두 포함합니다. 새로 추가된(untracked) 파일은 status에는 보이지만 diff에는 내용이 없습니다. `git add` 후 실행하면 내용이 반영됩니다.
- 결과 문구는 반드시 사람이 읽고 수정한 뒤 사용하세요.

---

## 7. 프로젝트 구조

```
codyssey3-2/
├── main.py                 # CLI 진입점: 옵션 파싱 + 전체 흐름 조립
├── gitgen/
│   ├── git_utils.py        # git status / git diff 수집 (Git만 안다)
│   ├── prompts.py          # 프롬프트 구성 (AI에게 무엇을 요청할지)
│   ├── ai_client.py        # REST API 호출, 오류 처리 (HTTP만 안다)
│   ├── formatter.py        # 출력 파싱·검증·후처리·화면 출력
│   └── safe_mode.py        # 마스킹 + 전송량 제한
├── tests/test_formatter.py # 포맷/안전 모드 단위 테스트
└── README.md
```

흐름: `git_utils`(수집) → `safe_mode`(선택) → `prompts`(프롬프트) → `ai_client`(API 1회) → `formatter`(검증/출력)

각 모듈이 한 가지 책임만 가지므로, 예를 들어 AI 제공사를 바꿀 때는 `ai_client.py`만, 출력 규칙을 바꿀 때는 `formatter.py`만 수정하면 됩니다.

## 8. 테스트

```bash
python -m unittest discover -s tests
```
