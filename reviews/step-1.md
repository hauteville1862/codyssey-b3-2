# 1단계 Git 수집 검수

`feature/git-collect`의 커밋 전 작업 트리를 검수했다. `git diff main`에 포함된 `PLAN.md`와 `.gitignore`, 새 파일 `git_collector.py`와 `main.py`를 확인했다. PLAN 5장 완료 확인의 일반 시나리오는 통과했다. 비어 있는 `.git`이 있는 하위 폴더에서 상위 저장소를 수집하는 문제는 수정이 필요하다.

## 발견 사항

- **[필수] 하위 폴더에서 상위 저장소의 변경을 수집함** · `git_collector.py:37`, `git_collector.py:95`, `main.py:26`  
  임시 저장소의 하위 폴더에 빈 `.git` 디렉터리를 만들고 `pr`을 실행했다. 루트 검사를 통과했고, Git은 상위 저장소를 찾아 그 브랜치와 변경 파일 수를 출력한 뒤 종료 코드 0을 반환했다. 미션 상세 67줄의 저장소 루트 제한에 어긋난다. D14에 빈 `.git`이 없는 일반 하위 폴더를 막는 방식에서 한 단계 더 나아가, 현재 위치의 `.git`이 실제 Git 메타데이터를 가리키는지 확인한다. 일반 저장소는 메타데이터 디렉터리를, 연결된 worktree와 서브모듈은 `gitdir:` 파일과 대상 디렉터리를 확인한다. 잘못된 표식은 기존 루트 오류로 처리하면 Git 명령 범위를 지킬 수 있다.
- **[권장] diff 본문의 일부 제어 문자를 새 줄로 셈** · `git_collector.py:33`, `main.py:40`  
  파일의 한 줄에 세로 탭을 넣고 수정하면 Git의 LF 기준 diff는 10줄인데 CLI에 사용되는 값은 11줄이다. `str.splitlines()`가 세로 탭 등도 줄 경계로 처리하기 때문이다. 현재처럼 끝의 LF를 제거한 diff를 합칠 경우, 텍스트가 비어 있으면 0을 반환하고 그 외에는 LF 개수에 1을 더한다.

## 통과 및 검증 범위

- **[참고] 변경 없음, E04** · `PLAN.md:113`, `git_collector.py:24`, `main.py:35`  
  깨끗한 복제본에서 `commit`과 `pr` 모두 변경 없음 안내를 출력하고 코드 0으로 종료했다. 브랜치 헤더만 존재하는 경우도 변경 없음으로 처리했다.
- **[참고] 파일 수와 diff 수집, D9** · `git_collector.py:82`, `git_collector.py:91`, `main.py:39`  
  임시 복제본에서 한 파일에 스테이징된 수정과 추가 작업 트리 수정을 겹치고, 하위 폴더에 공백과 한글이 든 새 파일을 뒀다. 변경 파일 2개와 새 파일 1개가 표시됐고, 각 수정은 해당 diff 필드에 들어갔다. 추적 전 새 파일은 경로만 수집됐다.
- **[참고] 브랜치와 일반 루트 검사, D9·D14** · `git_collector.py:39`, `git_collector.py:56`, `main.py:32`  
  `main`, `feature/git-collect`, 첫 커밋 전 `feature/first`에서 브랜치 이름이 맞았다. `.git`이 없는 하위 폴더와 저장소 밖에서는 지정된 루트 오류와 종료 코드 1을 확인했다.
- **[참고] Git 명령 범위와 수집 분리, E08** · `git_collector.py:43`, `git_collector.py:91`, `main.py:27`, `PLAN.md:70`  
  미션 상세 175줄의 범위 안에서 `git status`와 `git diff` 계열만 호출한다. 수집기는 구조화된 결과를 반환하고 CLI가 화면 출력을 담당한다. 수집기를 직접 호출해 비용과 API 설정 없이 검증할 수 있고, 모델이나 제공자 변경은 향후 AI 호출 모듈에 국한할 수 있다. AI 호출은 계획상 3단계다. 1단계 범위를 벗어나는 기능은 발견하지 못했다.
- **[참고] D10과 무시 파일 변경** · `PLAN.md:35`, `PLAN.md:109`, `.gitignore:3`  
  D10 결정과 5장 공통 절차가 일치한다. 검수 산출물은 지정된 경로에 작성했다. `__pycache__/` 무시는 Python 실행 산출물에 한정된다. `git diff --check main`도 통과했다.
- **[참고] Python 3.10 호환성** · `git_collector.py:7`, `main.py:7`  
  두 파일을 Python 3.10 문법으로 파싱했고 사용한 표준 라이브러리 API도 3.10에 있다. CLI와 수집기 실행 검증에는 환경에 설치된 Python 3.15.2를 사용했다. Python 3.10 인터프리터에서의 실행은 미검증이다.

## 재검수

`feature/git-collect`의 `git diff main`과 새 Python 파일을 다시 검토했다. 이전 세로 탭 줄 수 오류는 해결됐다. 빈 `.git` 디렉터리도 거부하지만, 루트 검사에는 여전히 누락된 검증과 새 회귀가 있다.

- **[필수] HEAD만 있는 하위 폴더에서 여전히 상위 저장소를 수집함** · `git_collector.py:46`, `git_collector.py:53`, `git_collector.py:110`  
  임시 저장소의 하위 폴더에 빈 `.git`을 만들면 지정된 오류와 코드 1을 반환했다. 같은 폴더에 `ref: refs/heads/main` 한 줄만 든 `.git/HEAD`를 추가하자 루트 검사를 통과했고, CLI는 상위 브랜치 `feature/git-collect`를 표시하고 코드 0으로 종료했다. HEAD 파일 유무만으로 실제 저장소 경계를 확인할 수 없다. 직접 발견한 메타데이터 디렉터리와 gitfile의 대상에 같은 검증을 적용하고, 유효한 HEAD와 객체·참조 저장 구조를 확인한다. 연결된 worktree는 `commondir`가 가리키는 공용 디렉터리를 기준으로 확인한다. Git 명령을 추가하지 않고 잘못된 표식을 기존 루트 오류로 처리할 수 있다.
- **[권장] 메타데이터 경로 끝에 공백이 있는 정상 저장소를 거부함** · `git_collector.py:50`  
  메타데이터 경로가 `metadata `로 끝나는 분리 저장소에서 Git의 `status`는 성공했지만 CLI는 루트 오류를 반환했다. 수정 전에는 파일 존재 검사로 이 저장소를 허용했다. 두 번의 `.strip()`이 유효한 경로 문자를 제거한다. Git이 쓰는 `gitdir: ` 접두사와 줄 끝의 CR/LF만 제거하고 경로의 공백은 보존한다. 파일시스템 경로는 바이트로 처리하거나 `os.fsdecode()`로 변환하면 UTF-8로 표현할 수 없는 경로도 보존할 수 있다.
- **[권장] 읽을 수 없는 gitfile에서 안내 대신 traceback 출력** · `git_collector.py:49`, `main.py:28`  
  임시 저장소의 `.git` 파일 읽기 권한을 제거하자 `PermissionError`가 CLI까지 전파됐다. gitfile을 열고 읽는 구간의 `OSError`를 원인을 담은 `GitError`로 바꾸면 기존 `[ERROR]` 처리로 종료할 수 있다.
- **[참고] diff 줄 수 수정 통과** · `git_collector.py:33`, `main.py:40`  
  기존 세로 탭 사례를 스테이징된 diff와 함께 재현했다. 두 Git diff의 LF 기준 합계와 CLI 표시가 모두 20줄이었다. 추가 수정 사항은 없다.
- **[참고] 1단계 기본 동작과 D9·E04 통과** · `PLAN.md:113`, `git_collector.py:108`, `main.py:32`  
  깨끗한 임시 복제본의 `commit`과 `pr`은 변경 없음 안내와 코드 0을 반환했다. `pr`에 브랜치 이름이 맞게 표시됐고, 생성한 linked worktree도 정상 동작했다. 수정·스테이징·새 파일을 함께 둔 경우 변경 파일 2개와 새 파일 1개가 표시됐고, 스테이징 전후 diff와 추적 전 파일 이름이 각각 수집됐다. 일반 하위 폴더와 빈 `.git` 디렉터리는 거부됐다. D14의 잘못된 표식 처리에는 위 수정이 필요하다.
- **[참고] E08과 미션 범위 통과** · `PLAN.md:70`, `git_collector.py:60`, `git_collector.py:108`  
  실행 코드의 Git 명령은 `status`와 `diff` 계열로 제한되며, 루트 검사는 파일시스템만 읽는다. CLI·수집 분리가 유지되어 API 없이 수집기를 직접 검증할 수 있었다. 미션 범위 밖 기능은 발견하지 못했고 `git diff --check main`도 통과했다. 실행에는 Python 3.15.2를 사용했다.

## 3차 검수

`feature/git-collect`의 `git diff main`과 새 Python 파일을 검토했다. 이전 지적 세 건은 각각 원래 재현 조건에서 해결됐다. 루트 제한은 콜론이 포함된 경로와 저장소를 지정하는 환경 변수에서 여전히 우회된다.

- **[필수] 저장소 경로에 콜론이 있으면 하위 폴더에서 상위 저장소를 수집함** · `git_collector.py:47`, `git_collector.py:57`, `git_collector.py:59`  
  macOS의 임시 경로 `repo:colon/nested`에 HEAD만 있는 `.git`을 두고 `pr`을 실행했다. Git은 콜론을 `GIT_CEILING_DIRECTORIES`의 경로 구분자로 해석해 지정한 부모 경로를 탐색 경계로 적용하지 못했다. CLI는 상위 저장소 브랜치를 표시하고 코드 0으로 종료했다. 각 호출에 전역 옵션 `--git-dir=.git`과 `--work-tree=.`를 주고 Git이 현재 폴더의 표식을 직접 검증하도록 하면 경로 목록에 의존하지 않아도 된다. 임시 저장소에서 이 옵션 조합으로 일반 저장소, 연결된 worktree, 분리 메타데이터 저장소의 `status`와 두 `diff` 호출이 성공했고, 가짜 표식은 거부됐다.
- **[필수] 상속된 Git 환경 변수가 현재 폴더의 루트 검사를 무력화함** · `git_collector.py:47`, `git_collector.py:59`  
  콜론이 없는 일반 하위 폴더에서도 HEAD만 있는 `.git`을 두고 `GIT_DIR`과 `GIT_WORK_TREE`를 상위 저장소로 지정하면 `pr`이 상위 브랜치를 표시하고 코드 0으로 종료했다. Git은 환경에 명시된 저장소를 사용하므로 탐색 경계가 적용되지 않는다. 위 전역 옵션으로 두 위치를 고정하거나 저장소 선택을 덮어쓰는 환경 변수를 자식 프로세스에서 제거한다. 전역 옵션 방식은 두 환경 변수가 설정된 상태에서도 가짜 표식을 거부했다.
- **[참고] 이전 지적 세 건의 원래 사례 통과** · `git_collector.py:42`, `git_collector.py:57`, `git_collector.py:64`, `main.py:28`  
  일반 경로에서는 `.git`이 없는 하위 폴더, 빈 `.git`, HEAD만 든 `.git` 모두 지정된 루트 오류와 코드 1을 반환했다. 공백으로 끝나는 메타데이터 경로를 쓴 분리 저장소는 정상 동작했고, gitfile 읽기 권한을 제거한 경우 Git의 권한 오류가 `[ERROR]`와 코드 1로 전달됐다. traceback은 출력되지 않았다. 루트 경계에 남은 수정은 위 두 항목에 적었다.
- **[참고] 1단계 기본 동작, D9·E04 통과** · `PLAN.md:113`, `git_collector.py:33`, `git_collector.py:107`, `main.py:32`  
  깨끗한 복제본의 `commit`과 `pr`은 변경 없음 안내를 표시했고, `pr`의 브랜치 이름도 일치했다. 연결된 worktree도 동작했다. 스테이징된 수정과 추가 수정, 추적 전 한글 파일을 함께 둔 경우 변경 파일 2개, 새 파일 1개, diff 20줄을 확인했다. 두 diff는 각각 수집됐고 세로 탭은 추가 줄로 세지 않았으며, 추적 전 파일은 이름만 수집됐다. 이 사례의 추가 수정 사항은 없다.
- **[참고] E08과 미션 범위 통과** · `PLAN.md:70`, `git_collector.py:51`, `git_collector.py:111`, `main.py:27`  
  실행 코드는 `git status`, `git diff`, `git diff --cached`만 사용한다. 수집기를 API나 CLI 출력과 분리해 검증할 수 있으며 미션 범위 밖 기능은 발견하지 못했다. `git diff --check main`과 Python 3.10 문법 파싱을 통과했다. 실행 검증은 Python 3.15.2 및 Apple Git 2.50.1에서 했다. 이 항목의 추가 수정 사항은 없다.

## 4차 검수

`feature/git-collect`의 `git diff main`과 새 Python 파일을 검토했다. 3차 지적 두 건은 각각 원래 재현 조건에서 해결됐다. 임시 저장소에서 루트 제한에 영향을 주는 두 가지 추가 조건을 재현했다.

- **[필수] 상속된 `GIT_COMMON_DIR`가 HEAD만 있는 폴더를 저장소로 인식하게 함** · `git_collector.py:56`, `git_collector.py:58`  
  하위 폴더에 HEAD만 든 `.git`을 두고 `GIT_COMMON_DIR`을 상위 저장소의 `.git`으로 지정했다. CLI가 종료 코드 0과 브랜치 및 변경 없음 안내를 출력했다. `--git-dir`과 `--work-tree`는 공용 객체·참조 위치를 별도로 지정하는 이 환경 변수에 영향을 주지 않는다. 자식 프로세스 환경에서 `GIT_COMMON_DIR`을 제거하고, 연결된 worktree는 Git이 자체 `commondir` 파일을 읽도록 한다. 환경 변수를 제거한 호출에서 가짜 표식은 거부됐고 정상 worktree는 동작했다.
- **[필수] 작업 트리가 없는 bare 저장소를 수집 대상으로 취급함** · `git_collector.py:47`, `git_collector.py:56`, `git_collector.py:63`  
  임시 폴더의 `.git`에 bare 복제본을 만들었다. 일반 `git status`는 작업 트리가 필요하다는 오류를 반환했지만, CLI는 빈 상위 폴더를 작업 트리로 강제해 추적 파일 5개가 삭제됐다고 보고했다. `--git-dir=.git`으로 메타데이터 위치를 고정하고 `--work-tree=.` 강제 지정을 제거한 뒤, 상속된 `GIT_WORK_TREE`도 자식 환경에서 제거한다. Git의 작업 트리 필요 오류는 루트 오류로 안내할 수 있다. 임시 저장소에서 이 조합은 bare 사례를 거부했고 일반 저장소, 연결된 worktree, 분리 메타데이터 저장소의 `status`는 성공했다.
- **[참고] 3차 지적 두 건과 이전 루트 오류 사례 통과** · `git_collector.py:42`, `git_collector.py:56`, `git_collector.py:63`, `main.py:28`  
  일반 경로와 콜론이 들어간 경로의 하위 폴더에서 `.git` 없음, 빈 `.git`, HEAD만 있는 `.git`을 각각 거부했다. 마지막 조건에 `GIT_DIR`과 `GIT_WORK_TREE`로 상위 저장소를 지정해도 루트 오류와 코드 1을 반환했다. 공백으로 끝나는 메타데이터 경로를 가진 분리 저장소는 정상 동작했다. 읽을 수 없는 gitfile은 traceback 없이 Git의 권한 오류를 `[ERROR]`로 표시했다. 이 재현 사례의 추가 수정 사항은 없다.
- **[참고] 1단계 기본 동작과 D9·E04 통과** · `PLAN.md:113`, `git_collector.py:33`, `git_collector.py:106`, `main.py:32`  
  깨끗한 복제본의 `commit`과 `pr`은 변경 없음 안내와 코드 0을 반환했다. 브랜치 이름이 일치했고 연결된 worktree도 동작했다. 스테이징된 변경과 추가 수정, 추적 전 한글 파일을 하나씩 준비했을 때 변경 파일 2개, 새 파일 1개, diff 20줄을 확인했다. diff는 스테이징 전후로 구분됐고 세로 탭을 줄 경계로 세지 않았다. 추적 전 파일은 이름만 수집됐다. 추가 수정 사항은 없다.
- **[참고] E08과 Git 명령 범위 통과** · `PLAN.md:70`, `git_collector.py:51`, `git_collector.py:110`, `main.py:27`  
  호출은 전역 옵션이 붙은 `git status`, `git diff`, `git diff --cached`로 제한된다. 수집기는 CLI 출력 및 AI 호출과 분리돼 직접 검증할 수 있다. 미션 범위 밖 기능은 발견하지 못했다. `git diff --check main`과 Python 3.10 문법 파싱은 통과했다. 실행에는 Python 3.15.2와 Apple Git 2.50.1을 사용했다. 추가 수정 사항은 없다.

**1단계 통과 여부 — 보류. 저장소 루트 판정의 필수 항목 두 건이 남아 있다.**

## 5차 검수

4차 검수의 필수 항목 두 건과 요청된 정상 동작을 임시 저장소에서 확인했다.

- **[참고] 4차 필수 항목 해결 — 상속된 `GIT_COMMON_DIR`** · `git_collector.py:59`, `git_collector.py:67`, `main.py:28`  
  HEAD만 있는 `.git`을 하위 폴더에 만들고 `GIT_COMMON_DIR`이 상위 저장소의 `.git`을 가리키도록 실행했다. 자식 Git에 환경 변수가 전달되지 않아 CLI가 지정된 루트 오류를 출력하고 코드 1로 종료했다. 추가 수정 사항은 없다.
- **[참고] 4차 필수 항목 해결 — `.git` 위치의 bare 저장소** · `git_collector.py:56`, `git_collector.py:67`, `main.py:28`  
  임시 폴더의 `.git`에 bare 저장소를 복제해 실행했다. 작업 트리를 강제하지 않으므로 Git이 수집을 거부했고, CLI가 지정된 루트 오류를 출력하고 코드 1로 종료했다. 추가 수정 사항은 없다.
- **[참고] 일반 저장소와 연결된 worktree 정상 동작** · `git_collector.py:108`, `main.py:32`, `main.py:39`  
  깨끗한 일반 저장소의 `commit`과 `pr`, 연결된 worktree의 `pr`은 모두 변경 없음 안내와 코드 0을 반환했다. 두 저장소 유형에서 스테이징된 수정과 추가 수정이 같은 파일에 있고 새 파일 하나가 있을 때, 각각 변경 파일 2개, 새 파일 1개, diff 20줄을 확인했다. 스테이징 전후 diff는 구분됐고 추적 전 파일은 이름만 수집됐다. 추가 수정 사항은 없다.

**1단계 통과 여부 — 통과. 4차 필수 항목 두 건이 해결됐고 요청된 정상 동작을 확인했다.**
