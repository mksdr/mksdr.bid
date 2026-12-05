"""Check generated pages in Chromium and record local HTTP transfer sizes."""

import argparse
import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

from check_site import Markup
from serve_site import SECURITY_HEADERS, serve

ORIGIN = "https://mksdr.bid"
VIEWS = (
    ({"width": 320, "height": 800}, "light"),
    ({"width": 768, "height": 960}, "dark"),
    ({"width": 1440, "height": 900}, "light"),
)
ATOM = "{http://www.w3.org/2005/Atom}"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


def local_context(browser, address, **options):
    context = browser.new_context(service_workers="block", **options)
    external = []
    response_errors = []

    def route_request(route):
        url = urlsplit(route.request.url)
        if (url.scheme, url.netloc) != ("https", "mksdr.bid"):
            external.append(route.request.url)
            route.abort()
            return
        target = address + url.path
        if url.query:
            target += "?" + url.query
        response = route.fetch(url=target, max_redirects=0)
        if response.status >= 400 and url.path != "/verification-missing/":
            response_errors.append(f"{response.status} {url.path}")
        route.fulfill(response=response)

    context.route("**/*", route_request)
    return context, external, response_errors


def navigate(page, path, status=200):
    response = page.goto(ORIGIN + path, wait_until="load")
    assert response is not None and response.status == status, f"Unexpected status for {path}"
    for header, value in SECURITY_HEADERS.items():
        assert response.headers.get(header.lower()) == value, f"Missing {header} for {path}"


def check_no_javascript(browser, address, fixture):
    for viewport, scheme in VIEWS:
        context, external, errors = local_context(
            browser, address, viewport=viewport, color_scheme=scheme, java_script_enabled=False,
            reduced_motion="reduce",
        )
        try:
            page = context.new_page()
            navigate(page, "/")
            expect(page.locator("main h1")).to_be_visible()

            page.keyboard.press("Tab")
            expect(page.get_by_role("link", name="본문으로 건너뛰기")).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.locator("#main")).to_be_focused()
            page.get_by_role("link", name="프로젝트", exact=True).click()
            expect(page.get_by_role("heading", name="프로젝트", exact=True)).to_be_visible()
            if fixture:
                page.get_by_role("link", name="검증용 프로젝트", exact=True).click()
                expect(page.get_by_text("Experimental", exact=True)).to_be_visible()
            elif not page.locator(".entries .entry").count():
                expect(page.get_by_text("현재 소개된 프로젝트가 없습니다.")).to_be_visible()

            page.get_by_role("link", name="블로그", exact=True).click()
            expect(page.get_by_role("heading", name="블로그", exact=True)).to_be_visible()
            if fixture:
                page.get_by_role("link", name="다음 페이지").click()
                expect(page).to_have_url(ORIGIN + "/blog/page/2/")
                page.get_by_role("link", name="검증용 글 1", exact=True).click()
                expect(page.locator("main h1")).to_have_text("검증용 글 1")
                expect(page.get_by_role("navigation", name="목차")).to_be_visible()
                page.get_by_role("link", name="첫 번째 절", exact=True).click()
                expect(page).to_have_url(ORIGIN + "/blog/fixture-1/#example-section")
                highlighted = page.locator(f'link[href$="giallo-{scheme}.css"]')
                expect(highlighted).to_have_count(1)
                page.get_by_role("link", name="다음 글 · 검증용 글 2", exact=True).click()
                expect(page.locator("main h1")).to_have_text("검증용 글 2")
                page.get_by_role("link", name="태그 · 테스트").click()
                expect(page.locator("main h1")).to_have_text("테스트")
                page.get_by_role("link", name="다음 페이지").click()
                expect(page.get_by_role("link", name="검증용 글 1", exact=True)).to_be_visible()
                page.get_by_role("link", name="검증용 글 1", exact=True).click()
                page.get_by_role("link", name="카테고리 · 기록").click()
                expect(page.locator("main h1")).to_have_text("기록")
            elif not page.locator(".entries .entry").count():
                expect(page.get_by_text("아직 발행된 글이 없습니다.")).to_be_visible()

            page.get_by_role("link", name="연락", exact=True).click()
            expect(page.get_by_role("heading", name="연락")).to_be_visible()
            if fixture:
                expect(page.get_by_role("link", name="검증용 이메일")).to_have_attribute(
                    "href", "mailto:verification@example.test",
                )
            else:
                expect(page.locator("main .prose")).to_be_visible()
            navigate(page, "/verification-missing/", status=404)
            expect(page.get_by_role("heading", name="페이지를 찾을 수 없습니다")).to_be_visible()
            navigate(page, "/blog/page/1/")
            expect(page).to_have_url(ORIGIN + "/blog/")
            assert not external and not errors, (external, errors)
            print(f"No JavaScript: {viewport['width']} px, {scheme}, {'fixture' if fixture else 'public'}")
        finally:
            # Chromium may still be fetching the favicon after the page loads.
            context.unroute_all(behavior="wait")
            context.close()


def page_paths(root):
    for file in sorted(root.rglob("*.html")):
        relative = file.relative_to(root).as_posix()
        if Markup(file.read_text(encoding="utf-8")).redirect:
            continue
        if PurePosixPath(relative).name == "index.html":
            relative = relative.removesuffix("index.html")
        yield "/" + quote(relative)


def check_accessibility(browser, address, root, axe):
    for color_scheme in ("light", "dark"):
        context, external, errors = local_context(
            browser, address, color_scheme=color_scheme, viewport={"width": 320, "height": 850},
        )
        try:
            context.add_init_script(path=axe)
            context.add_init_script("""
                window.siteCspViolations = [];
                document.addEventListener("securitypolicyviolation", event => {
                    window.siteCspViolations.push(event.violatedDirective + " " + event.blockedURI);
                });
            """)
            page = context.new_page()
            audited = 0
            for path in page_paths(root):
                navigate(page, path)
                expect(page.locator("main h1")).to_have_count(1)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Horizontal overflow: {path}"
                findings = page.evaluate("(tags) => axe.run({runOnly: {type: 'tag', values: tags}})", AXE_TAGS)
                assert not findings["violations"], [(path, rule["id"], [node["target"] for node in rule["nodes"]])
                                                   for rule in findings["violations"]]
                assert not page.evaluate("window.siteCspViolations"), f"CSP violation: {path}"
                audited += 1
            assert not external and not errors, (external, errors)
            print(f"axe WCAG A/AA and 320 px reflow: {audited} pages, {color_scheme}, {root.name}")
        finally:
            context.unroute_all(behavior="wait")
            context.close()


def check_feed(address, fixture):
    with urlopen(address + "/atom.xml") as response:
        assert response.headers.get_content_type() == "application/atom+xml"
        feed = ElementTree.fromstring(response.read())
    assert feed.tag == ATOM + "feed"
    assert feed.find(ATOM + "id") is not None
    assert feed.findtext(ATOM + "updated")
    assert feed.findtext(ATOM + "author/" + ATOM + "name") == "mksdr"
    entries = feed.findall(ATOM + "entry")
    if fixture:
        assert any(entry.findtext(ATOM + "title") == "검증용 글 9" for entry in entries)
    else:
        assert not any("검증용 글" in (entry.findtext(ATOM + "title") or "") for entry in entries)
    print(f"Atom: {len(entries)} entries")


def transfer_sizes(address, raw_report, output):
    rows = json.loads(raw_report.read_text(encoding="utf-8"))
    sizes = {}
    for row in rows:
        for name in row["files"]:
            if name not in sizes:
                request = Request(address + "/" + quote(name), headers={"Accept-Encoding": "gzip"})
                with urlopen(request) as response:
                    sizes[name] = len(response.read())
        row["http_body_bytes"] = sum(sizes[name] for name in row["files"])
        print(f"HTTP body {row['page']}: {row['http_body_bytes']:,} B (gzip where smaller)")
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--axe", type=Path, required=True)
    parser.add_argument("--raw-report", type=Path, required=True)
    parser.add_argument("--transfer-report", type=Path, required=True)
    parser.add_argument("--channel", help="Use an installed Chromium channel, such as chrome")
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        for root, fixture in ((args.public, False), (args.fixture, True)):
            with serve(root) as address:
                check_no_javascript(browser, address, fixture)
                check_accessibility(browser, address, root, args.axe)
                check_feed(address, fixture)
                if not fixture:
                    transfer_sizes(address, args.raw_report, args.transfer_report)
        browser.close()


if __name__ == "__main__":
    main()
