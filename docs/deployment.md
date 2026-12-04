# 정적 호스팅

검증이 성공한 GitHub Actions 실행에서 `static-site`를 다운로드해 문서 루트에 푼다. `index.html`을 디렉터리 인덱스로 제공하고 누락 경로에서는 `404.html`을 응답 본문으로 사용하며 상태는 404로 유지한다. 절대 경로가 가리키는 운영 주소는 `https://mksdr.bid/`이다.

- **Cloudflare Pages**에서 직접 업로드를 사용하면 생성된 파일을 등록할 수 있다. 헤더는 호스트 전용 `_headers` 파일을 배포 사본에 추가하거나 호스트 설정으로 지정한다.
- **GitHub Pages**에서 GitHub Actions를 게시 소스로 쓰면 검증된 결과를 Pages 형식으로 업로드한 후 배포할 수 있다. 사용자 지정 도메인은 저장소의 Pages 설정에 지정한다. 임의 응답 헤더가 필요한 경우 해당 헤더를 적용할 수 있는 정적 호스트를 사용한다.
- **Nginx**는 `root`와 `index index.html`, `try_files $uri $uri/ =404`, `error_page 404 /404.html`을 사용한다. 404 응답에도 헤더를 적용하려면 각 `add_header`에 `always`를 사용한다.
- **Caddy**는 `root`와 `file_server`를 사용한다. `handle_errors`에서 응답 상태를 보존하며 `404.html`을 제공할 수 있다. `header` 지시어로 아래 값을 설정한다.

## 응답 헤더

| 헤더 | 권장 값 |
| --- | --- |
| Content-Security-Policy | `default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; media-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` |
| Referrer-Policy | `strict-origin-when-cross-origin` |
| X-Content-Type-Options | `nosniff` |
| Permissions-Policy | `camera=(), microphone=(), geolocation=()` |
| Strict-Transport-Security | `max-age=31536000` |

HSTS는 운영 HTTPS와 인증서가 준비된 후 적용한다. HTTP를 HTTPS로 리디렉션한다. `atom.xml`에는 가능하면 `application/atom+xml`, CSS에는 `text/css`, SVG에는 `image/svg+xml`을 제공한다. `nosniff`를 적용한 상태에서 파일의 Content-Type과 브라우저 동작을 함께 확인한다.

로컬 검증 서버는 HSTS를 제외한 위 헤더와 실제 404 상태 코드를 사용한다. 운영 전에는 최종 호스트에서 HTTPS, 주요 경로, 404, Atom, 헤더, 그리고 외부 자동 요청이 없는지 다시 확인한다.

Zola가 생성한 첫 페이지 별칭에는 인라인 리디렉션과 일반 링크가 있다. 위 CSP를 적용하면 브라우저는 인라인 스크립트를 차단하며, 방문자는 일반 링크로 이동할 수 있다. JavaScript를 끈 경우에는 HTML 리디렉션이 동작한다. 정적 호스트가 HTTP 리디렉션을 지원하면 별칭 경로에 적용할 수 있다.

[Cloudflare Pages 헤더 문서](https://developers.cloudflare.com/pages/configuration/headers/) · [GitHub Pages 게시 문서](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Nginx 헤더 문서](https://nginx.org/en/docs/http/ngx_http_headers_module.html) · [Caddy 오류 처리 문서](https://caddyserver.com/docs/caddyfile/directives/handle_errors)
