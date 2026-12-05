# 커밋 메시지 규칙

이 문서는 저장소의 변경 이력을 깔끔하게 남기고 CI 검사를 통과하기 위한 커밋 제목 규칙을 정리한다.

## 기본 형식

커밋 제목은 **Conventional Commits** 형식(`type(scope)!: description`)을 따른다. `scope`와 `!`(호환성이 깨지는 변경)는 필요할 때만 붙인다. 자세한 본문이나 푸터가 필요하면 제목 아래 한 줄을 비우고 작성한다.

- `type`은 영문자로 시작해야 하며 영문자·숫자·하이픈(`-`)을 쓸 수 있다.
- 콜론(`:`) 뒤에는 공백을 한 칸 띄우고 설명을 적는다.

| 자주 쓰는 타입 | 의미 | 예시 |
| --- | --- | --- |
| `feat` | 새 글, 프로젝트, 페이지, 기능 추가 | `feat(site): add project index` |
| `fix` | 오타, 깨진 링크, 스타일/동작 오류 수정 | `fix: correct the Atom link` |
| `docs` | README, 가이드 등 문서 수정 | `docs: rewrite README and deployment guide` |
| `refactor` | 동작이나 URL 구조는 유지·개선하는 코드 정리 | `refactor(urls)!: rename archived project paths` |
| `ci` | GitHub Actions 워크플로 및 검증 환경 수정 | `ci: pin Zola version to 0.23.6` |

## 로컬 훅으로 미리 검사하기 (선택)

커밋할 때마다 내 컴퓨터에서 제목 형식을 자동으로 확인하려면, 저장소 루트에서 아래 명령을 한 번 실행한다. Git for Windows에 포함된 셸에서도 동작하며 VS Code나 JetBrains IDE에서 커밋할 때도 같이 적용된다.

```sh
git config --local core.hooksPath .githooks
```

이미 다른 `core.hooksPath`를 쓰고 있다면 `git config --show-origin --get core.hooksPath`로 기존 경로를 먼저 확인한 뒤, 기존 훅을 유지하면서 [.githooks/commit-msg](../.githooks/commit-msg)의 검사 호출만 연결한다. 형식 오류가 뜨면 제목을 고쳐 다시 커밋하고, 이미 만든 커밋을 수정할 때는 해당 브랜치의 공유 상태를 먼저 확인한다.

## GitHub PR 자동 검사

`main` 브랜치로 PR을 열면 새로 추가된 커밋의 제목을 모두 검사한다. 규칙에 어긋난 제목이 있으면 Actions 로그에 해당 커밋 ID가 표시된다. 검사를 통과한 PR은 rebase 방식으로 병합하며, PR 제목과 커밋 본문은 이 검사 대상에서 제외되므로 자유롭게 작성해도 된다.
