# 커밋 메시지 규칙

커밋 제목은 `type(scope)!: description` 형식을 사용한다. 범위와 `!`는 선택 사항이다. 타입은 영문자로 시작하며, 영문자·숫자·하이픈을 사용할 수 있다. 필요한 본문과 푸터는 제목 다음에 빈 줄을 두고 추가한다.

- `feat(site): add project index`
- `fix: correct the Atom link`
- `refactor(urls)!: rename archived project paths`

## 로컬 훅 활성화

복제본마다 저장소 루트에서 한 번 실행한다. Git for Windows에 포함된 셸로도 동작한다.

```sh
git config --local core.hooksPath .githooks
```

기존 훅 경로가 있다면 `git config --show-origin --get core.hooksPath`로 위치를 확인하고, 기존 훅을 유지하면서 `.githooks/commit-msg`의 검사 호출을 연결한다. JetBrains나 VS Code에서 커밋해도 같은 Git 훅 설정을 적용한다.

형식 오류가 나면 제목을 고쳐 다시 커밋한다. 이미 만든 커밋을 고칠 때는 해당 브랜치의 협업 상태를 먼저 확인한다.

## GitHub

`main`으로 보내는 PR에서 새로 추가된 커밋의 메시지를 검사한다. 잘못된 제목이 있으면 Actions 로그에 해당 커밋 ID가 표시된다. 검사 통과 후 rebase 방식으로 병합한다. PR 제목과 커밋 본문은 이 검사에서 자유롭게 작성할 수 있다.
