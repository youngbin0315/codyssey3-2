# AI Git 커밋/PR 자동 생성기

Git 변경 사항(`git status`, `git diff`)을 AI API에 전달해 **커밋 메시지**와 **PR 제목/본문 초안**을 터미널에 출력하는 Python CLI 도구입니다.

AI API 연동의 핵심은 "어떤 입력을 주느냐"입니다. 이 프로젝트는 단순 호출이 아니라 **프롬프트와 API 파라미터를 설계하고, 생성 결과를 검증/보정하는 것**까지 하나의 흐름으로 구현했습니다.

- Python 3.10 이상, **외부 라이브러리 설치 불필요** (표준 라이브러리만 사용)
- 초안 텍스트 출력까지만 수행합니다. `git push`, GitHub PR 자동 생성은 하지 않습니다.
- 생성 결과는 정답이 아니라 **초안**입니다. 반드시 검토 후 적용하세요.

## 목차

1. 설치
2. 환경변수(API Key) 설정
3. 사용법
4. 출력 예시
5. 파라미터 실험 결과 (temperature / max-tokens)
6. 출력 검증 규칙
7. safe-mode (민감정보 대응)
8. 주의사항 (운영 관점)
9. 프로젝트 구조 / 테스트

---

## 1. 설치

```bash
git clone https://github.com/youngbin0315/codyssey3-2.git
cd codyssey3-2
python --version   # 3.10 이상 확인
```

## 2. 환경변수(API Key) 설정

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
| `AI_API_URL` | 선택 | API 주소 변경 (기본: Anthropic Messages API). 호스트만 적으면 `/v1/messages`를 자동으로 붙임 |
| `AI_API_FORMAT` | 선택 | `anthropic` 또는 `openai`. 생략하면 주소로 자동 판별(`chat/completions` 포함 시 openai) |
| `AI_MODEL` | 선택 | `--model` 옵션의 기본값 |

### 중계 서버(교육장 등)에서 받은 키를 쓰는 경우

Anthropic이 직접 발급한 키(`sk-ant-...`)가 아니라 기관이 발급한 키는 **해당 기관 서버 주소**로 보내야 합니다. 이 프로젝트는 아래 설정으로 실험했습니다.

```powershell
# Windows PowerShell
$env:PYTHONUTF8=1
$env:AI_API_KEY="기관에서_받은_키"
$env:AI_API_URL="https://copa.codyssey.kr"
$env:AI_MODEL="claude-haiku-4"
```

- 호스트만 적어도 `https://copa.codyssey.kr/v1/messages`로 요청됩니다.
- 실행 로그에 요청 주소와 모델이 표시되므로(`AI API 요청 중... (주소, 모델: ...)`) 어디로 요청이 가는지 확인할 수 있습니다. 키는 출력하지 않습니다.
- 환경변수는 해당 터미널 창에서만 유지됩니다.

---

## 3. 사용법

**Git이 초기화된 프로젝트 루트**에서 실행합니다.

```bash
python main.py commit     # 커밋 메시지 생성
python main.py pr         # PR 제목/본문 생성
```

### 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` | `claude-sonnet-4-6` (또는 `AI_MODEL`) | 사용할 모델 |
| `--temperature` | `0.3` | 0.0~1.0. 낮을수록 일관적, 높을수록 다양함 |
| `--max-tokens` | `1024` | 응답 최대 길이(토큰) |
| `--safe-mode` | 꺼짐 | 민감정보 마스킹 + diff 전송량 제한 |
| `--max-files` / `--max-lines` | `10` / `200` | safe-mode 전송 한도 |
| `--dry-run` | 꺼짐 | API 호출 없이 AI에 보낼 프롬프트만 출력 |

```bash
python main.py commit --temperature 0.0 --max-tokens 300
python main.py pr --temperature 1.0 --max-tokens 1000
python main.py commit --safe-mode
python main.py commit --safe-mode --dry-run
```

---

## 4. 출력 예시

아래는 모두 실제 실행 결과입니다. (모델: `claude-haiku-4`)

### 커밋 메시지

```
$ python main.py commit
[INFO] Git status 수집 완료: 6개 파일 변경 감지
[INFO] Git diff 수집 완료: 237줄
[INFO] AI API 요청 중... (https://copa.codyssey.kr/v1/messages, 모델: claude-haiku-4)
[INFO] AI API 호출 횟수: 1회
[DONE] 커밋 메시지 생성 완료

--- Commit Message ---
feat: 교육장 등 중계 서버 API 지원 및 마스킹 개선

- AI_API_URL, AI_API_FORMAT, AI_MODEL 환경변수 추가로 Anthropic/OpenAI 호환 API 서버 지원 (ai_client.py)
- 비밀값 마스킹 정확도 향상: 코드 식별자는 보존하고 따옴표 감싼 리터럴과 .env 스타일만 마스킹 (safe_mode.py)
- API 요청 시 엔드포인트와 모델명 로깅으로 디버깅 용이성 개선 (main.py)
----------------------
[INFO] 생성 결과는 초안입니다. 반드시 검토 후 사용하세요.
```

### PR 제목/본문

```
$ python main.py pr --temperature 0.0 --max-tokens 1000
[INFO] Git status 수집 완료: 4개 파일 변경 감지
[INFO] 현재 브랜치: docs/update-readme-examples
[INFO] Git diff 수집 완료: 185줄
[INFO] AI API 요청 중... (https://copa.codyssey.kr/v1/messages, 모델: claude-haiku-4)
[INFO] AI API 호출 횟수: 1회
[DONE] PR 초안 생성 완료

--- PR Title ---
docs: README 업데이트 및 AI 클라이언트 다중 API 형식 지원

--- PR Body ---
## Why
- 교육장 등 중계 서버에서 제공하는 API를 사용하는 경우에 대한 문서가 부족함
- Anthropic API뿐만 아니라 OpenAI 호환 API도 지원하도록 확장하여 유연성 증대 필요
- 사용자가 API 주소만 입력해도 자동으로 엔드포인트를 구성할 수 있도록 개선 필요

## What
- README에 새로운 환경변수 `AI_API_FORMAT`, `AI_MODEL` 설명 추가
- README에 중계 서버 사용 시나리오에 대한 설정 예시 추가
- `ai_client.py`에 `get_api_url()` 함수 추가: 호스트만 입력 시 `/v1/messages` 자동 붙임
- `ai_client.py`에 `_detect_format()` 함수 추가: URL 패턴으로 API 형식 자동 판별
- `ai_client.py`에 `_build_request()` 함수 추가: Anthropic/OpenAI 형식에 맞게 요청 본문 생성
- `ai_client.py`에 `_parse_response()` 함수 추가: 응답 형식에 맞게 파싱
- `ai_client.py`에 `describe_endpoint()` 함수 추가: 로그에 요청 대상 표시
- `DEFAULT_MODEL`을 환경변수 `AI_MODEL`로 오버라이드 가능하도록 변경
- `main.py`의 로그 메시지에 API 엔드포인트와 모델명 표시

## How to Test
- 기본 Anthropic API 사용: `export AI_API_KEY="sk-ant-..."` 후 `python main.py --help` 실행하여 정상 작동 확인
- OpenAI 호환 API 사용: `export AI_API_URL="https://api.openai.com/v1/chat/completions" AI_API_KEY="sk-..."` 후 실행하여 형식 자동 판별 확인
- 호스트만 입력: `export AI_API_URL="https://custom-server.com"` 후 실행하여 `/v1/messages` 자동 붙음 확인
- 커스텀 모델: `export AI_MODEL="gpt-4"` 후 실행하여 기본값 변경 확인
- 로그 출력 확인: 실행 시 "AI API 요청 중... (https://..., 모델: ...)" 형식으로 표시되는지 확인
----------------------
[INFO] 생성 결과는 초안입니다. 반드시 검토 후 사용하세요.
```

> **검토 필요 사례**: 위는 AI가 만든 초안 그대로입니다. How to Test에 PowerShell에서 동작하지 않는 `export` 명령, 기능 검증이 되지 않는 `--help`, 실험 환경과 다른 모델명(`gpt-4`)이 포함되어 있어, 실제 PR에는 직접 수정해서 사용했습니다.

### 오류 / 예외 상황

```
$ python main.py commit        # API Key 미설정
[INFO] Git status 수집 완료: 1개 파일 변경 감지
[INFO] Git diff 수집 완료: 9줄
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
예) export AI_API_KEY="YOUR_KEY"

$ python main.py commit        # 변경 사항 없음
[INFO] 변경 사항이 없습니다. 생성하지 않고 종료합니다.
```

> 변경 사항 확인이 API Key 확인보다 먼저 일어납니다. Key 오류를 확인하려면 파일을 하나 수정한 뒤 실행하세요.

---

## 5. 파라미터 실험 결과 (temperature / max-tokens)

같은 변경 사항(diff 185줄)에 `pr` 명령을 옵션만 바꿔 실행했습니다.

| 옵션 | 실행 | 관찰 결과 |
|---|---|---|
| `--temperature 0.0 --max-tokens 1000` | 2회 | **두 번 모두 제목과 본문이 글자 하나까지 동일**(재현성). 변경된 함수명을 diff 그대로 짚어 사실 중심으로 정리. 규칙을 충족해 후처리 없이 통과 |
| `--temperature 1.0 --max-tokens 1000` | 2회 | 같은 diff인데 **실행마다 제목, 항목 수, 강조점이 달라짐**(What 9개/7개, How to Test 6개/4개). 규칙은 충족했으나 How to Test에 존재하지 않는 옵션(`--prompt`)이나 잘못된 실행 명령이 섞여 사람의 검토가 필요함 |
| `--temperature 0.3 --max-tokens 100` | 1회 | 응답이 Why 중간에서 **잘림**. 경고 출력 후 누락된 섹션을 후처리로 보충 |

### temperature 비교: 제목과 항목 구성

| 항목 | 0.0 | 1.0 (1차) | 1.0 (2차) |
|---|---|---|---|
| 제목 | `README 업데이트 및 ... 다중 API 형식 지원` | `README 환경변수 설명 추가 및 ... 다중 형식 지원` | `README 환경변수 문서 확충 및 ... 다중 API 형식 지원` |
| What 항목 수 | 9 | 9 | 7 |
| How to Test 항목 수 | 5 | 6 | 4 |

- 낮은 값은 **일관성/재현성**이 필요한 커밋·PR 용도에 적합해 기본값을 0.3으로 두었습니다.
- 높은 값은 같은 입력에서도 관점이 달라져, 한 실행에서는 다른 실행이 놓친 변경(Bearer 헤더 추가)을 짚기도 했지만 사실과 다른 내용이 섞일 위험도 있었습니다.

### max-tokens 비교: 응답이 잘리는 경우

```
$ python main.py pr --temperature 0.3 --max-tokens 100
[INFO] Git status 수집 완료: 4개 파일 변경 감지
[INFO] 현재 브랜치: docs/update-readme-examples
[INFO] Git diff 수집 완료: 185줄
[INFO] AI API 요청 중... (https://copa.codyssey.kr/v1/messages, 모델: claude-haiku-4)
[INFO] AI API 호출 횟수: 1회
[INFO] 경고: max_tokens 한도에서 응답이 잘렸을 수 있습니다. --max-tokens 값을 늘려 보세요.
[DONE] PR 초안 생성 완료

--- PR Title ---
docs: README 업데이트 및 AI 클라이언트 다중 API 형식 지원

--- PR Body ---
## Why
- 교육장 등 중계 서버에서 제공하는 API를 사용하는 경우에 대한 문서 부족
- Anthropic API뿐만 아니라 OpenAI 형식의

## What
- (내용 없음: 직접 보완해 주세요)

## How to Test
- (내용 없음: 직접 보완해 주세요)
----------------------
[INFO] [검증] 'What' 섹션이 없어 추가했습니다.
[INFO] [검증] 'What' 섹션에 불릿이 없어 자리표시자를 넣었습니다.
[INFO] [검증] 'How to Test' 섹션이 없어 추가했습니다.
[INFO] [검증] 'How to Test' 섹션에 불릿이 없어 자리표시자를 넣었습니다.
[INFO] 생성 결과는 초안입니다. 반드시 검토 후 사용하세요.
```

- `max_tokens`는 요약을 알아서 짧게 만드는 옵션이 아니라 **응답 길이의 상한**입니다. 작으면 AI가 쓰다가 중간에서 끊깁니다.
- 후처리 검증이 **구조 규칙(섹션, 불릿)** 은 보장했지만, 잘린 문장의 내용까지 복구하지는 못합니다. 그래서 잘림 경고와 함께 값을 늘려 재실행하도록 안내합니다.
- PR 본문 전체가 나오려면 1000 안팎이 필요했고, 기본값을 1024로 정한 근거입니다.

---

## 6. 출력 검증 규칙

AI가 규칙을 어길 수 있으므로, 출력 전에 **후처리**로 보정하고 보정 내역을 `[INFO] [검증]`으로 알려줍니다. 재생성은 API를 다시 호출해 비용이 늘고 결과도 보장되지 않아서, **호출 1회로 끝나는 후처리**를 선택했습니다.

| 대상 | 규칙 | 위반 시 |
|---|---|---|
| 커밋 제목 | 50자 이내 권장, 최대 72자 | 50자 초과 시 안내, 72자 초과 시 잘라냄 |
| PR 제목 | 최대 80자 | 잘라냄 |
| PR 본문 | `Why` / `What` / `How to Test` 섹션 필수 | 없는 섹션 추가 |
| 각 PR 섹션 | 불릿 최소 1개 | 문장을 불릿으로 변환하거나 자리표시자 삽입 |

---

## 7. safe-mode (민감정보 대응)

`git diff`에는 API Key, 비밀번호, 이메일 같은 민감정보가 섞여 있을 수 있고, 이 내용은 외부 AI 서버로 전송됩니다. `--safe-mode`는 전송 전에 두 가지를 적용합니다.

| 구분 | 정책 | 동작 |
|---|---|---|
| (A) 마스킹 | API Key(`sk-...`, `ghp_...`, `AKIA...`), Bearer 토큰, 따옴표로 감싼 `password`/`secret`/`token` 값, `.env` 스타일 `API_KEY=...`, 이메일, 휴대폰 번호, 개인키 블록 | `[MASKED_...]`로 치환 |
| (B) 전송 제한 | 기본 최대 **10개 파일 / 200줄** (`--max-files`, `--max-lines`로 조정) | 초과분은 `[... 이하 diff 생략 ...]` 처리 |
| 민감 파일 | `.env`, `*.pem`, `id_rsa` 등 | 내용을 보내지 않음 |

### 실행 1: 마스킹 확인 (`--safe-mode --dry-run`)

README에 `password = "..."` 형태의 더미 값을 임시로 추가한 뒤 실행하면 AI에 전달될 diff에서 값이 가려집니다. (실제 키가 아닌 더미 값이며, 확인 후 삭제했습니다.)

```
$ python main.py commit --safe-mode --dry-run
[INFO] Git status 수집 완료: 1개 파일 변경 감지
[INFO] Git diff 수집 완료: 9줄
[INFO] [SAFE MODE] 전송 파일 1/1개, 9줄, 마스킹 1건 {'key=value secret': 1}
...
[git diff]
diff --git a/README.md b/README.md
@@ -1,3 +1,4 @@
 # demo
 
 설명 한 줄
+password = "[MASKED_SECRET]"

[INFO] --dry-run: API를 호출하지 않았습니다. (API 호출 0회)
```

### 실행 2: 전송량 제한 발동

변경이 237줄, 5개 파일일 때 한도(200줄)에 걸려 일부만 전송되었습니다.

```
$ python main.py commit --safe-mode --dry-run
[INFO] Git diff 수집 완료: 237줄
[INFO] [SAFE MODE] 전송 파일 4/5개, 201줄, 마스킹 0건
[INFO] [SAFE MODE] 제한 초과로 diff 일부만 전송합니다.
```

(201줄은 마지막에 붙는 `[... 이하 diff 생략 ...]` 안내 줄이 포함된 값입니다.)

### safe-mode ON/OFF 결과 비교

| 구분 | safe-mode ON | safe-mode OFF |
|---|---|---|
| 전송 diff | 201줄, 4/5개 파일 (`tests/` 제외, `main.py` 중간까지) | 237줄, 5/5개 파일 |
| 제목 | `feat: 교육장 등 중계 서버 API 지원 및 문서 개선` | `feat: 교육장 등 중계 서버 API 지원 및 마스킹 개선` |
| `safe_mode.py` 변경 | "마스킹 규칙 개선"으로 뭉뚱그려 언급 | 별도 불릿으로 구체적으로 언급 |
| `main.py` 로깅 변경 | **요약에서 빠짐** (diff가 잘려 AI가 보지 못함) | 언급함 |
| 공통 | 형식 규칙 충족, 핵심 변경은 동일하게 파악 | 테스트 파일 변경은 둘 다 언급 없음 |

전송량 제한은 외부로 나가는 정보를 줄이는 대신, 한도를 넘는 변경은 요약에서 빠질 수 있습니다. 변경이 클 때는 `--max-lines`를 늘리거나 커밋 단위를 나누는 것을 권장합니다.

### 마스킹 오탐 수정 사례

첫 구현에서는 `key: value` 패턴 규칙이 `api_key: str` 같은 **코드의 변수명/타입 표기까지** 마스킹하는 오탐이 있었습니다. 실제 비밀값이 없는 변경에서 5건이 마스킹되었습니다.

- 수정: **따옴표로 감싼 값**(`password = "..."`)과 **`.env` 스타일**(`API_KEY=...`, 대문자 변수명)만 대상으로 규칙을 좁힘
- 결과: 같은 종류의 변경에서 마스킹 5건 → 0건. 코드 식별자는 보존되고 진짜 비밀 형태만 가려짐
- 마스킹은 오탐과 미탐 사이에서 규칙을 조정해야 하며, 완벽하지 않습니다. 확신이 없을 때는 `--dry-run`으로 전송 내용을 먼저 확인하세요.

---

## 8. 주의사항 (운영 관점)

### 민감정보
- 민감한 변경이 있을 때는 `--safe-mode`를 사용하고, 필요하면 `--dry-run`으로 AI에 전송될 내용을 먼저 확인하세요.
- API Key는 환경변수로만 관리하고, 코드/README/스크린샷에 노출하지 마세요.
- 생성된 커밋/PR 문구는 **환각**(없는 옵션이나 명령을 지어냄), 잘못된 실행 환경 안내 등이 섞일 수 있어 반드시 검토 후 사용하세요.

### 비용 / 요청 횟수
- `commit`, `pr` 명령은 **실행 1회당 API를 정확히 1번만** 호출하며, 로그에 호출 횟수를 출력합니다.
- diff가 클수록 입력 토큰이 늘어 비용이 증가합니다. 큰 변경은 나눠서 커밋하거나 `--safe-mode`로 전송량을 제한하세요.
- 저렴한 모델(예: `claude-haiku-4`)과 필요한 만큼의 `--max-tokens`를 권장합니다.
- 파라미터 실험은 같은 diff에서 필요한 횟수만 실행하세요.

### 기타
- `git diff`는 스테이징된 변경과 아직 스테이징되지 않은 변경을 모두 포함합니다. 새로 추가된(untracked) 파일은 status에는 보이지만 diff에는 내용이 없습니다. `git add` 후 실행하면 내용이 반영됩니다.
- 커밋 하나에 여러 목적의 변경이 섞여 있으면 요약도 뭉뚱그려집니다. 변경을 목적별로 나누어 커밋하세요.

---

## 9. 프로젝트 구조 / 테스트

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

각 모듈이 한 가지 책임만 가지므로, AI 제공사를 바꿀 때는 `ai_client.py`만, 출력 규칙을 바꿀 때는 `formatter.py`만 수정하면 됩니다.

```bash
python -m unittest discover -s tests
```