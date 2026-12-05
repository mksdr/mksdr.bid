# 정적 호스팅 및 배포 안내

이 문서는 빌드된 `mksdr.bid` 정적 파일을 실제 웹 호스팅에 올려 `https://mksdr.bid/`로 서빙하는 방법과 권장 응답 헤더를 정리한다.

## 기본 배포 흐름

이 사이트는 별도의 앱 서버나 DB가 없는 순수 정적 사이트다. [CI 워크플로](../.github/workflows/site.yml)의 검증을 통과해 만들어진 `static-site` 아티팩트를 내려받아 정적 호스트의 문서 루트에 풀기만 하면 바로 동작한다.

로컬에서 직접 `zola build`로 생성한 `public/`을 쓸 때도 [README](../README.md)에 적힌 것과 동일한 Zola 버전과 검증 절차를 거치는 것이 안전하다. 운영 도메인 기준 주소는 `https://mksdr.bid/`다.

### 호스트가 맞춰 줘야 하는 기본 동작

- 디렉터리 기본 파일로 `index.html`을 제공한다.
- 없는 경로에 접근했을 때 상태 코드는 `404`로 유지하면서 응답 본문으로 `404.html`을 반환한다.
- HTTP 요청은 HTTPS로 리디렉션한다.

## 호스팅 환경별 적용 방법

- **Cloudflare Pages**: GitHub `main`에 푸시되면 Actions가 사이트를 검증한 뒤 Wrangler로 `public/`을 `mksdr-bid` 프로젝트의 운영 브랜치에 업로드한다. 계정 ID는 Actions 시크릿 또는 변수 `CLOUDFLARE_ACCOUNT_ID`, 토큰은 시크릿 `CLOUDFLARE_API_TOKEN`에 등록한다. 다른 프로젝트를 사용하면 Actions 변수 `CLOUDFLARE_PAGES_PROJECT`에 프로젝트 이름을 지정한다. Git 연동 프로젝트를 사용한다면 Pages의 운영·미리보기 자동 빌드를 끈다. 응답 헤더는 배포 사본에 호스트 전용 `_headers` 파일을 넣거나 Cloudflare 대시보드 규칙으로 지정한다.
- **GitHub Pages**: Actions를 게시 소스로 설정하고 검증이 끝난 결과물을 Pages 아티팩트로 올려 배포한다. 커스텀 도메인(`mksdr.bid`)은 저장소 Pages 설정에 지정한다. GitHub Pages는 임의 HTTP 헤더 설정을 지원하지 않으므로, 엄격한 보안 헤더까지 직접 제어해야 한다면 별도 정적 호스트를 사용한다.
- **Nginx**: `root`와 `index index.html`, `try_files $uri $uri/ =404`, `error_page 404 /404.html`을 설정한다. `404` 응답에도 보안 헤더를 빠뜨리지 않으려면 각 `add_header` 지시어 끝에 `always`를 붙인다.
- **Caddy**: `root`와 `file_server`를 사용한다. `handle_errors` 블록으로 상태 코드를 유지한 채 `404.html`을 내려주고, `header` 지시어로 아래 보안 헤더를 적용한다.

## 권장 HTTP 응답 헤더 및 MIME 타입

외부 스크립트 실행이나 의도치 않은 제3자 요청을 차단하기 위해 아래 응답 헤더를 권장한다.

| 헤더 | 권장 값 |
| --- | --- |
| `Content-Security-Policy` | `default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; media-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `X-Content-Type-Options` | `nosniff` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| `Strict-Transport-Security` | `max-age=31536000` |

### 운영 전 체크리스트

- **HTTPS와 HSTS**: HSTS(`Strict-Transport-Security`)는 운영 HTTPS와 TLS 인증서가 완전히 준비된 뒤에 켠다.
- **콘텐츠 타입**: `nosniff`를 적용한 상태에서 파일 형식이 어긋나지 않도록 `atom.xml`은 가능하면 `application/atom+xml`, CSS는 `text/css`, SVG는 `image/svg+xml`로 서빙되는지 확인한다.
- **별칭(`aliases`) 경로 동작**: Zola가 생성하는 페이지 별칭 리디렉션 HTML에는 인라인 스크립트와 일반 이동 링크가 함께 들어간다. 위 CSP를 적용하면 브라우저는 인라인 스크립트를 차단하므로 방문자는 일반 링크를 통해 이동하게 되며, 정적 호스트에서 HTTP 리디렉션을 직접 설정할 수 있다면 서버 측 리디렉션으로 대체해도 된다.
- **로컬 대조 확인**: 로컬 검증 서버([serve_site.py](../scripts/serve_site.py))는 HSTS를 제외한 위 헤더와 실제 `404` 상태 코드를 그대로 사용한다. 운영 반영 전 최종 호스트에서도 HTTPS, 주요 경로, `404`, Atom 피드, 응답 헤더, 외부 자동 요청 `0`건 여부를 다시 확인한다.

---

참고 문서: [Cloudflare Pages 헤더](https://developers.cloudflare.com/pages/configuration/headers/) · [GitHub Pages 게시 소스](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Nginx 헤더 모듈](https://nginx.org/en/docs/http/ngx_http_headers_module.html) · [Caddy 오류 처리](https://caddyserver.com/docs/caddyfile/directives/handle_errors)
