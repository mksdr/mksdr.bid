# mksdr.bid

안녕하세요, 대한민국의 개발자 **mksdr**입니다. 제 메인 도메인의 리포지토리에 찾아주셔서 감사합니다.  
이 리포지토리는 [https://mksdr.bid](https://mksdr.bid) 웹사이트의 소스와 콘텐츠를 관리하는 공간입니다. Python, React, 웹 개발, 생성형 인공지능, 데이터 주권, 인터넷 프라이버시 등에 관심이 있으며, 사이트를 통해 제가 만든 **프로젝트(포트폴리오)**, **블로그 글**, **개인 프로필과 연락처**를 확인하실 수 있습니다.

## 사이트 구성

이 사이트는 화려한 동적 기능보다 오래 남는 기록과 가벼운 열람 경험을 우선하는 정적 웹사이트입니다.

| 메뉴 | 역할 | 편집 위치 |
| --- | --- | --- |
| **홈** | 자기소개, 관심 분야, 주요 프로젝트, 최신 글 요약 | [content/_index.md](content/_index.md) |
| **프로젝트** | 만든 작업의 목적, 기술 스택, 기간, 결과물 정리 (포트폴리오) | [content/projects/](content/projects/_index.md) |
| **블로그** | 개발·학습·경험·생각을 정리한 글 (태그·카테고리 분류 지원) | [content/blog/](content/blog/_index.md) |
| **연락** | 공개된 이메일 및 GitHub 링크 | [content/contact.md](content/contact.md) |
| **Atom 피드** | 최근 블로그 글 구독용 XML 피드 (`/atom.xml`) | [templates/atom.xml](templates/atom.xml) |

### 설계 원칙

- **정적 HTML + Vanilla CSS**: Markdown과 TOML 원본을 Zola로 빌드해 순수 정적 파일만 배포합니다. 별도의 앱 서버나 데이터베이스를 두지 않습니다.
- **Zero-JS 열람 · 제3자 요청 0건**: JavaScript 없이 모든 탐색과 본문 열람이 가능하며, 외부 링크를 클릭하기 전까지 외부 서버나 웹 폰트에 요청을 보내지 않습니다.
- **경량 예산 & 접근성**: 모든 페이지의 비압축 리소스 합계를 **524,288바이트(512 KiB) 미만**으로 유지하고, 시스템 라이트·다크 모드와 WCAG 2.2 AA 접근성 기준을 따릅니다.

## 콘텐츠 작성 및 수정 방법

사이트 전체 설정(도메인, 제목, 작성자 등)은 [zola.toml](zola.toml)에서 관리합니다. 각 페이지와 글은 Markdown 파일에 TOML 프런트매터를 붙여 작성합니다.

### 1. 홈과 연락처 수정

- **홈([content/_index.md](content/_index.md))**: 제목, 짧은 소개 문구, `[extra]` 아래의 `topics` 배열(관심 분야)을 수정합니다.
- **연락([content/contact.md](content/contact.md))**: 공개된 연락 수단을 Markdown 링크(`mailto:`, GitHub 등)로 관리합니다. 공개 여부가 확인된 정보만 기록합니다.

### 2. 프로젝트 추가 (`content/projects/`)

`content/projects/` 아래에 새 `.md` 파일을 만듭니다. 홈 화면의 **주요 프로젝트** 영역에 띄우려면 `featured = true`를 추가합니다.

```toml
+++
title = "프로젝트 이름"
description = "한 줄 요약"
weight = 1

[extra]
purpose = "만든 목적"
stack = ["Python", "Zola"]
period = "2026"
status = "Active" # Active | Experimental | Maintained | Archived 중 선택
repository = "https://github.com/mksdr/example"
website = "https://example.com"
license = "MIT"
featured = true
+++

프로젝트 배경과 구현 내용을 작성합니다.
```

### 3. 블로그 글 작성 (`content/blog/`)

`content/blog/` 아래에 새 `.md` 파일을 만듭니다. 본문 제목은 `##`(H2)부터 시작하는 것을 권장하며, 코드 블록에는 언어를 명시해 하이라이트 CSS가 적용되도록 합니다.

```toml
+++
title = "글 제목"
description = "목록과 메타 태그에 쓰이는 짧은 요약"
date = 2026-12-05
# updated = 2026-12-06
# slug = "custom-url-slug"

[taxonomies]
categories = ["웹 개발"]
tags = ["Zola", "정적 사이트"]
+++

## 들어가며

본문을 작성합니다.
```

> **콘텐츠 작성 시 유의사항**
> - 한 번 공개한 글이나 프로젝트는 기존 URL이 깨지지 않도록 파일 경로 또는 명시적 `slug`를 유지해 주세요. 경로 변경이 꼭 필요하면 `aliases`에 이전 경로를 남깁니다.
> - 이미지는 해당 콘텐츠와 함께 두고 상대 경로로 연결하며, `alt` 대체 텍스트를 꼭 작성해 주세요.

## 관련 문서

- [정적 호스팅 및 배포 안내](docs/deployment.md) — 빌드 산출물을 호스팅에 올리는 방법과 권장 보안 헤더
- [커밋 메시지 규칙](docs/commit-policy.md) — 변경 이력 관리를 위한 Conventional Commits 규칙과 훅 설정

---

<details>
<summary>개발 환경, 빌드 및 자동 검증 상세 (Zola · Python · CI 기준)</summary>

로컬 빌드와 CI 검증에는 고정 버전 도구를 사용합니다. 정확한 다운로드 주소와 체크섬은 [CI 워크플로](.github/workflows/site.yml)를 참고해 주세요.

- **빌드 도구**: [Zola 0.23.6](https://github.com/getzola/zola/releases/tag/v0.23.6) (코드 강조 CSS 포함 정적 산출물 생성)
- **HTML / 접근성 검증**: Nu HTML Checker `24.10.17`, Playwright + `axe-core 4.10.3`

### 로컬 실행 및 검증 명령

```sh
# 로컬 개발 서버 및 빌드
zola serve
zola check --skip-external-links
zola build

# 단위 테스트, 링크·용량 검사, 임시 픽스처 검증
python -m unittest discover -s scripts -p 'test_*.py' -v
python scripts/check_site.py public --report public-budget.json
python scripts/build_fixture.py /tmp/mksdr-fixture
python scripts/check_site.py /tmp/mksdr-fixture
```

Windows에서는 `/tmp/mksdr-fixture` 대신 쓰기 가능한 임시 디렉터리 경로를 지정해 주세요. 픽스처 빌드는 별도 디렉터리에서 실행되므로 운영 산출물(`public/`)에 섞이지 않습니다.

### 검사와 용량 기준

- **페이지별 리소스 예산**: [check_site.py](scripts/check_site.py)가 생성된 모든 HTML의 내부 링크, 자동 로드 리소스, CSS 간접 참조를 추적해 페이지별 중복 제거 후 비압축 합계가 **524,288바이트 미만**(최대 허용 524,287바이트)인지 검사합니다.
  - 본문·UI용 이미지 및 SVG는 용량 합계에서 제외하고 경로와 외부 참조 여부만 검사합니다.
  - 파비콘과 자동 발견용 Atom 피드는 합계에 포함하며, 인라인 데이터는 해당 HTML/CSS 크기에 포함됩니다.
- **목표 크기**: HTML 30 KiB 이하, CSS 20 KiB 이하, JS 5 KiB 이하, 일반 페이지 100 KiB 이하, 호스트 외 글꼴·제3자 자동 요청 0건.
- **브라우저 및 전송 검증**: [verify_browser.py](scripts/verify_browser.py)로 `320`·`768`·`1440` CSS 픽셀 레이아웃, JS 비활성 탐색, 키보드 포커스, 코드 블록 색상, Atom 피드, 404 페이지, `axe-core` 자동 접근성 검사를 수행합니다. `public-transfer.json`은 로컬 서버에서 캐시 없이 측정한 응답 본문 크기(더 작은 쪽으로 gzip 적용)를 기록합니다.

</details>
