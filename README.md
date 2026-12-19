# codyssey-b3-2

내가 고친 코드 설명을 AI가 대신 써주는 도우미 만들기

Git 변경 사항(`git status`, `git diff`)을 읽어 커밋 메시지와 Pull Request 초안을 만들어 주는 Python CLI 도구입니다. 결과는 터미널에 출력만 하며, 커밋이나 PR 등록은 사용자가 직접 합니다.

> **개발 중:** 아래 내용은 미션 요구사항을 기준으로 먼저 작성한 사용법입니다. 프로그램을 구현한 뒤 실제 동작에 맞게 수정할 예정입니다.

## 설치 및 실행 방법

### 준비물

- Python 3.10 이상
- Git
- AI API Key

### 설치

```bash
git clone https://github.com/hauteville1862/codyssey-b3-2.git
cd codyssey-b3-2
```

<!-- TODO: 외부 패키지를 사용하면 설치 명령 추가 -->

### 실행

Git이 초기화된 프로젝트의 루트 디렉토리에서 실행합니다.

```bash
python main.py commit
```

## 환경변수(API Key) 설정 방법

API Key는 코드에 적지 않고 환경변수 `AI_API_KEY`로 설정합니다.

```bash
export AI_API_KEY="YOUR_KEY"
```

이 설정은 현재 터미널 창에서만 유지되므로, 새 창을 열면 다시 입력해야 합니다.

키를 설정하지 않고 실행하면 다음과 같이 출력하고 종료합니다.

```text
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
예) export AI_API_KEY="YOUR_KEY"
```

## 사용 예시

```bash
# 커밋 메시지 생성
python main.py commit

# PR 제목과 본문 생성
python main.py pr

# 옵션을 바꿔서 실행
python main.py commit --temperature 0.2 --max-tokens 300
```

### 옵션

| 옵션 | 설명 |
|---|---|
| `--model` | 사용할 AI 모델 |
| `--temperature` | 답변의 다양성. 낮을수록 결과가 일정합니다. |
| `--max-tokens` | 답변의 최대 길이. 너무 작으면 글이 중간에 끊길 수 있습니다. |
| `--safe-mode` | 민감정보를 가린 뒤 AI에 전송 |

<!-- TODO: 구현 후 옵션별 기본값 추가 -->

## 출력 예시

<!-- TODO: 구현 후 실제 실행 결과로 교체 -->

실제 문구는 변경 내용과 설정에 따라 달라집니다.

### 커밋 메시지

```text
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 128줄
[INFO] AI API 요청 중...
[DONE] 커밋 메시지 생성 완료

--- Commit Message ---
feat: 커밋 메시지 자동 생성 기능 추가

- git diff 결과를 AI 입력으로 전달하도록 구현
- API Key 미설정 시 안내 메시지 출력
----------------------
```

### PR 제목과 본문

```text
[INFO] 현재 브랜치: feature/commit-pr-generator
[INFO] AI API 요청 중...
[DONE] PR 초안 생성 완료

--- PR Title ---
feat: 커밋/PR 자동 생성 기능 추가

--- PR Body ---
## Why
- 커밋 메시지와 PR 설명을 작성하는 시간을 줄이기 위해 필요합니다.

## What
- git status, git diff 결과를 수집하는 기능 추가
- 커밋 메시지와 PR 초안 생성 기능 추가

## How to Test
- `python main.py commit` 실행 후 커밋 메시지 확인
- `python main.py pr` 실행 후 Why/What/How to Test 구조 확인
---------------
```

### 변경 사항이 없을 때

```text
[INFO] 변경 사항이 없습니다. 커밋 메시지를 생성하지 않고 종료합니다.
```

## 주의사항

### 민감정보

`git diff`에는 API Key, 비밀번호, 이메일 같은 민감정보가 포함될 수 있고, 이 내용은 외부 AI 서비스로 전송됩니다.

- 실행하기 전에 `git diff`로 전송될 내용을 확인하세요.
- 민감정보가 있을 수 있다면 `--safe-mode`를 사용하세요. API Key 형태의 문자열과 이메일 등을 가린 뒤 전송합니다.
- 모든 민감정보를 찾아내지는 못할 수 있으니, 안전 모드를 쓰더라도 직접 확인하세요.

### 비용과 요청 횟수

- AI API는 사용량에 따라 요금이 발생할 수 있습니다.
- `commit`과 `pr` 명령은 실행할 때마다 AI API를 1회 호출합니다.
- 변경 내용이 많을수록 비용이 늘어날 수 있으니, 작업을 작은 단위로 나눠 실행하는 것을 권장합니다.

### 결과 검토

AI가 만든 글에는 틀린 내용이 있을 수 있습니다. 초안으로만 사용하고, 반드시 직접 읽고 고친 뒤 적용하세요.
