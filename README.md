# mksdr.bid

프로젝트와 배움, 경험과 생각을 오래 보관하는 개인 정적 사이트다. Markdown과 TOML이 원본이며 Zola와 Tera가 의미 있는 HTML과 Vanilla CSS를 제공한다. 기본 빌드에는 Zola 바이너리만 필요하다.

## 개발

[Zola 0.23.6 공식 릴리스](https://github.com/getzola/zola/releases/tag/v0.23.6)에서 운영체제에 맞는 바이너리를 설치한다.

```sh
zola serve
zola check --skip-external-links
zola build
```

개발 주소는 `zola serve`가 출력한다. 최종 정적 파일은 `public/`에 생성된다. 사이트 기본 주소는 `zola.toml`에서 관리한다. 코드 강조 CSS도 Zola가 생성한다.

## 글과 프로젝트 작성

- 홈은 `content/_index.md`, 연락은 `content/contact.md`에서 편집한다. 확인된 연락 수단은 Markdown 링크로 작성한다. 이메일은 `mailto:` 링크로 제공할 수 있다. 연락 수단을 공개하면 현재 연락 수단이 없다는 문장을 교체한다.
- 블로그는 `content/blog/`에 Markdown 파일을 추가한다. TOML 프런트매터에는 `title`, 짧은 `description`, `date`, 필요한 경우 `updated`와 `slug`를 둔다. `[taxonomies]` 아래에 `tags`와 `categories` 배열을 둘 수 있다. 본문은 H2로 시작하고, 언어를 명시한 코드 블록을 사용할 수 있다.
- 프로젝트는 `content/projects/`에 Markdown 파일을 추가한다. `title`, `description`, 목록 순서인 `weight`를 지정한다. `[extra]`에 `purpose`, `stack` 배열, `period`, `status`, `repository`, `website`, `license`를 둘 수 있다. 홈에 표시하려면 `featured = true`를 설정한다. 상태는 Active, Experimental, Maintained, Archived 중 현재 상황에 맞춰 기록한다.
- 공개 후에는 파일 경로나 명시적 `slug`를 유지한다. 제목은 URL과 독립적으로 고칠 수 있다. 경로를 꼭 바꿔야 하면 기존 경로를 `aliases`에 추가하고 생성된 경로를 확인한다.
- 몸통과 UI용 이미지에는 대체 텍스트를 작성한다. 파일을 콘텐츠와 함께 저장하고 상대 경로를 쓴다. 본문 링크의 앵커를 바꾸면 해당 링크도 함께 검증한다. 공개 여부가 확인된 정보만 추가한다.

Atom에는 최근 글의 제목, 날짜, 요약과 영구 링크가 실린다. 첫 글이 올라오기 전에는 사이트 초기화 날짜가 들어간 빈 피드를 제공한다.

## 검증과 성능

```sh
python -m unittest discover -s scripts -p 'test_*.py' -v
python scripts/check_site.py public --report public-budget.json
python scripts/build_fixture.py /tmp/mksdr-fixture
python scripts/check_site.py /tmp/mksdr-fixture
```

Windows에서는 예시의 `/tmp/mksdr-fixture`를 쓰기 가능한 임시 디렉터리로 바꾼다. 검증용 콘텐츠는 별도 빌드에서 생성되며 운영 산출물에 들어가지 않는다.

HTML 검증은 Nu HTML Checker 24.10.17이 담당한다. 브라우저 검증은 Playwright와 axe-core를 사용하며 사이트 빌드와 독립적이다. [CI 설정](.github/workflows/site.yml)에 고정 버전, 내려받는 주소, 검사 명령이 있다.

- 검사기는 모든 생성 HTML을 순회하고 내부 링크, 자동 리소스와 CSS 간접 참조를 검사한다. 비압축 바이트를 페이지 단위로 중복 제거한 후 **524,288바이트 미만**인지 판단한다. 524,288바이트부터 실패한다. 남은 용량은 최대 허용치인 524,287바이트를 기준으로 한다.
- 본문·UI용 이미지와 SVG는 용량에서 제외하고 경로 및 외부 참조는 검사한다. 파비콘과 자동 발견용 Atom은 원본 크기에 포함한다. 내부 이동 링크와 명시적으로 내려받는 파일은 경로만 확인한다. 인라인 데이터는 포함된 HTML 또는 CSS의 크기에 이미 반영된다.
- HTML 30 KiB 이하, CSS 20 KiB 이하, JavaScript 5 KiB 이하, 일반 페이지 100 KiB 이하를 목표로 한다. 호스트 글꼴과 제3자 자동 요청은 0이다.
- 브라우저 검증은 320·768·1440 CSS 픽셀, JavaScript 비활성 탐색, 포커스, 코드 색상, Atom과 404를 확인한다. axe-core 결과는 자동화 범위의 증거이며 실제 보조기기 검증과 별도로 기록한다.
- `public-transfer.json`의 HTTP 크기는 로컬 서버에서 캐시 없이 동일한 리소스 집합을 요청해 측정한 응답 본문 크기다. 더 작은 경우 gzip을 사용한다. 응답 헤더, TLS 및 실제 운영 호스트의 압축 정책은 이 값과 별도로 취급한다.

## 배포

검증 워크플로의 `static-site`를 풀어 디렉터리 안의 파일을 정적 호스트의 문서 루트에 배치한다. 파일을 다시 생성할 경우 동일한 버전과 검증을 사용한다. 운영 주소는 `https://mksdr.bid/`로 설정되어 있다. [정적 호스트 배포 및 헤더](docs/deployment.md)를 참고한다.

정적 파일 제공을 위해 별도의 서버 코드, 세션, 리포지터리 API가 필요하지 않다. 소스와 운영 환경을 독립적으로 옮기는 설계는 [ADR 0001](docs/adr/0001-static-publishing.md)에 있다.
