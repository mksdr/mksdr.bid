"""Check generated HTML, including the files each page references."""

import argparse
from dataclasses import dataclass
from html.parser import HTMLParser
import json
import mimetypes
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urljoin, urlsplit

LIMIT = 524_288
SUGGESTED = 100 * 1024
SPACE = " \t\n\r\f"
CSS_TOKEN = re.compile(
    r"""/\*[\s\S]*?\*/|(?P<string>"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*')"""
    r"""|(?P<ident>(?:[-\w]|\\(?:[0-9a-fA-F]{1,6}[ \t\n\r\f]?|.))+)"""
    r"""|(?P<space>\s+)|(?P<punct>.)""",
    re.S,
)
CSS_ESCAPE = re.compile(r"\\(?:([a-fA-F0-9]{1,6})(?:\r\n|[ \t\n\r\f])?|([\s\S]))")
REFRESH = re.compile(r"""^\s*\d+(?:\.\d+)?\s*;\s*(?:url\s*=\s*)?['"]?(.*?)['"]?\s*$""", re.I)
ICONS = {"icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon"}
CONNECTIONS = {"preconnect", "dns-prefetch"}
FETCH_REL = {"stylesheet", "preload", "modulepreload", "prefetch", "prerender", "manifest"}


@dataclass(frozen=True)
class Reference:
    url: str
    role: str = "file"


def css_unescape(value):
    def substitute(match):
        if match[1]:
            codepoint = int(match[1], 16)
            if codepoint == 0 or 0xD800 <= codepoint <= 0xDFFF or codepoint > 0x10FFFF:
                return "\N{REPLACEMENT CHARACTER}"
            return chr(codepoint)
        return "" if match[2] in "\r\n\f" else match[2]

    return CSS_ESCAPE.sub(substitute, value)


def css_references(css):
    # Tokenize strings and comments before recognizing URL-bearing CSS syntax.
    tokens = [match for match in CSS_TOKEN.finditer(css) if match.lastgroup]
    for index, token in enumerate(tokens):
        name = css_unescape(token[0]).lower()
        following = index + 1
        while following < len(tokens) and tokens[following].lastgroup == "space":
            following += 1
        if following == len(tokens):
            continue
        next_token = tokens[following]

        if name == "import" and index and tokens[index - 1][0] == "@":
            if next_token.lastgroup == "string":
                yield Reference(css_unescape(next_token[0][1:-1]))
            continue

        if next_token[0] != "(":
            continue
        if name == "url":
            if following + 1 == len(tokens):
                continue
            first = following + 1
            while first < len(tokens) and tokens[first].lastgroup == "space":
                first += 1
            if first < len(tokens) and tokens[first].lastgroup == "string":
                yield Reference(css_unescape(tokens[first][0][1:-1]))
            else:
                pieces = []
                for part in tokens[first:]:
                    if part[0] == ")":
                        break
                    pieces.append(part[0])
                yield Reference(css_unescape("".join(pieces).strip()))
        elif name in {"image-set", "-webkit-image-set"}:
            depth = 1
            for part in tokens[following + 1:]:
                if part[0] == "(":
                    depth += 1
                elif part[0] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                elif depth == 1 and part.lastgroup == "string":
                    yield Reference(css_unescape(part[0][1:-1]), "image")


def srcset_urls(value):
    cursor = 0
    while cursor < len(value):
        while cursor < len(value) and value[cursor] in SPACE + ",":
            cursor += 1
        start = cursor
        while cursor < len(value) and value[cursor] not in SPACE:
            cursor += 1
        candidate = value[start:cursor]
        if not candidate:
            break
        yield candidate.rstrip(",")
        if candidate.endswith(","):
            continue
        depth = 0
        while cursor < len(value):
            character = value[cursor]
            cursor += 1
            if character == "(":
                depth += 1
            elif character == ")" and depth:
                depth -= 1
            elif character == "," and not depth:
                break


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.references = []
        self.ids = set()
        self.base = None
        self.redirect = False
        self.in_style = False
        self.feed(source)
        self.close()

    def add(self, url, role="file"):
        if url is not None:
            self.references.append(Reference(url, role))

    def handle_startendtag(self, tag, attributes):
        self.handle_starttag(tag, attributes)
        self.handle_endtag(tag)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        if attrs.get("style"):
            self.references.extend(css_references(attrs["style"]))
        if tag == "style":
            self.in_style = True
        if tag == "base" and "href" in attrs and self.base is None:
            self.base = attrs["href"]
        if tag in {"a", "area"}:
            self.add(attrs.get("href", attrs.get("xlink:href")), "link")

        if tag == "link":
            rel = set((attrs.get("rel") or "").lower().split())
            if rel & ICONS:
                role = "icon"
            elif rel & CONNECTIONS:
                role = "connection"
            elif "manifest" in rel:
                role = "manifest"
            elif rel & FETCH_REL or "pingback" in rel:
                role = "image" if attrs.get("as") == "image" else "file"
            elif "canonical" in rel:
                role = "local-link"
            elif "alternate" in rel and attrs.get("type") in {"application/atom+xml", "application/rss+xml"}:
                role = "file"
            else:
                role = "link"
            self.add(attrs.get("href"), role)

        if "src" in attrs:
            image = tag == "img" or (tag == "input" and attrs.get("type") == "image")
            self.add(attrs["src"], "image" if image else "file")
        for attribute in ("srcset", "imagesrcset"):
            if attrs.get(attribute):
                for url in srcset_urls(attrs[attribute]):
                    self.add(url, "image")
        if tag == "object":
            self.add(attrs.get("data"))
        if tag == "video":
            self.add(attrs.get("poster"), "image")
        if tag in {"body", "td", "th", "table"}:
            self.add(attrs.get("background"), "image")
        if tag == "form":
            self.add(attrs.get("action"), "local-link")
        if attrs.get("formaction"):
            self.add(attrs["formaction"], "local-link")
        for url in (attrs.get("ping") or "").split():
            self.add(url, "connection")
        if tag in {"iframe", "frame"} and attrs.get("srcdoc"):
            embedded = Markup(attrs["srcdoc"])
            self.references.extend(embedded.references)
            self.add(embedded.base, "connection")
        if tag == "meta":
            prop = (attrs.get("property") or "").lower()
            content = attrs.get("content")
            if prop in {"og:image", "og:image:url", "og:image:secure_url", "twitter:image"}:
                self.add(content, "image")
            if prop in {"og:audio", "og:audio:url", "og:video", "og:video:url"}:
                self.add(content)
            if (attrs.get("http-equiv") or "").lower() == "refresh" and content:
                redirect = REFRESH.fullmatch(content)
                if redirect:
                    self.redirect = True
                    self.add(redirect[1])
        if tag not in {"a", "area", "base", "link"}:
            for attribute in ("href", "xlink:href"):
                if attribute in attrs:
                    self.add(attrs[attribute], "image" if tag in {"image", "use", "feimage"} else "file")
        for attribute in ("fill", "stroke", "filter", "clip-path", "mask", "marker-start", "marker-mid", "marker-end"):
            if attrs.get(attribute):
                self.references.extend(css_references(attrs[attribute]))

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.references.extend(css_references(data))


class Site:
    def __init__(self, root, base_url):
        self.files = {path.relative_to(root).as_posix(): path for path in root.rglob("*") if path.is_file()}
        self.base_url = base_url.rstrip("/") + "/"
        parsed = urlsplit(self.base_url)
        self.origin = (parsed.scheme.lower(), parsed.netloc.lower())
        self.prefix = unquote(parsed.path)
        self.markup = {}
        self.styles = {}
        self.manifests = {}

    def document(self, name):
        if name not in self.markup:
            self.markup[name] = Markup(self.files[name].read_text(encoding="utf-8"))
        return self.markup[name]

    def stylesheet(self, name):
        if name not in self.styles:
            self.styles[name] = list(css_references(self.files[name].read_text(encoding="utf-8")))
        return self.styles[name]

    def manifest(self, name):
        if name not in self.manifests:
            value = json.loads(self.files[name].read_text(encoding="utf-8"))
            icons = list(value.get("icons", []))
            for shortcut in value.get("shortcuts", []):
                icons.extend(shortcut.get("icons", []))
            self.manifests[name] = [Reference(icon["src"], "icon") for icon in icons]
            self.manifests[name] += [Reference(image["src"], "image") for image in value.get("screenshots", [])]
            self.manifests[name] += [
                Reference(value[field], "local-link") for field in ("start_url", "scope") if value.get(field)
            ]
        return self.manifests[name]

    def url(self, name):
        relative = name.removesuffix("index.html") if PurePosixPath(name).name == "index.html" else name
        return self.base_url + relative

    def local_file(self, url):
        path = unquote(url.path or "/")
        if not path.startswith(self.prefix):
            return None
        relative = path[len(self.prefix):]
        if relative and relative in self.files:
            return relative
        index = f"{relative.rstrip('/')}/index.html".lstrip("/")
        return index if index in self.files else None

    def inspect(self, page):
        sizes = {page: self.files[page].stat().st_size}
        exclusions = set()
        errors = set()
        visited = set()
        pending = [(page, "file")]

        while pending:
            name, role = pending.pop()
            if (name, role) in visited:
                continue
            visited.add((name, role))
            suffix = PurePosixPath(name).suffix.lower()
            mime = mimetypes.guess_type(name)[0] or ""
            if role == "icon" or (role != "image" and not mime.startswith("image/")):
                sizes[name] = self.files[name].stat().st_size
            else:
                exclusions.add(name)

            base = self.url(name)
            try:
                if suffix in {".html", ".htm", ".svg"}:
                    document = self.document(name)
                    refs = document.references
                    if document.base is not None:
                        self.resolve(Reference(document.base, "connection"), base, name, errors)
                        base = urljoin(base, document.base)
                elif suffix == ".css":
                    refs = self.stylesheet(name)
                elif role == "manifest" or suffix == ".webmanifest":
                    refs = self.manifest(name)
                else:
                    refs = []
            except (ValueError, OSError, TypeError, KeyError) as error:
                errors.add(f"{name}: {error}")
                continue
            for ref in refs:
                child = self.resolve(ref, base, name, errors)
                if child is not None and ref.role not in {"link", "local-link", "connection"}:
                    pending.append((child, ref.role))
        return sizes, exclusions.difference(sizes), sorted(errors)

    def resolve(self, ref, base, owner, errors):
        raw = ref.url.strip()
        if not raw or raw.startswith("#") and ref.role not in {"link", "local-link"}:
            return None
        # Browsers treat backslashes in network URLs as path separators.
        try:
            url = urlsplit(urljoin(base, raw.replace("\\", "/")))
        except ValueError:
            errors.add(f"{owner}: invalid URL {raw!r}")
            return None
        scheme = url.scheme.lower()
        if scheme == "data" and ref.role not in {"link", "local-link", "connection", "manifest"}:
            # Inline bytes are already part of the containing HTML or stylesheet.
            return None
        if ref.role == "link" and scheme in {"mailto", "tel"}:
            return None
        if (scheme, url.netloc.lower()) != self.origin:
            if ref.role != "link" or scheme not in {"http", "https"}:
                errors.add(f"{owner}: external or unsupported {ref.role}: {raw}")
            return None
        if ref.role == "connection":
            return None
        target = self.local_file(url)
        if target is None:
            errors.add(f"{owner}: missing {ref.role}: {raw}")
            return None
        if url.fragment and target.lower().endswith((".html", ".htm", ".svg")):
            if unquote(url.fragment).split(":~:text=")[0] not in self.document(target).ids:
                if not unquote(url.fragment).startswith(":~:text="):
                    errors.add(f"{owner}: missing fragment: {raw}")
        return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--base-url", default="https://mksdr.bid/")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    site = Site(args.directory, args.base_url)
    pages = sorted(name for name in site.files if name.lower().endswith((".html", ".htm")))
    if not pages:
        parser.error(f"no HTML pages in {args.directory}")

    report = []
    for page in pages:
        sizes, excluded, errors = site.inspect(page)
        total = sum(sizes.values())
        passed = total < LIMIT and not errors
        remaining = LIMIT - 1 - total
        print(f"{'PASS' if passed else 'FAIL'} {page}: {total:,} B; headroom {remaining:,} B")
        for name, size in sorted(sizes.items()):
            print(f"  {size:>8,} B  {name}")
        if excluded:
            print(f"  Excluded image/SVG files: {', '.join(sorted(excluded))}")
        if total >= LIMIT:
            print(f"  ERROR: {total:,} B must be strictly below {LIMIT:,} B")
        if total > SUGGESTED:
            print(f"  Target: above {SUGGESTED:,} B")
        for error in errors:
            print(f"  ERROR: {error}")
        report.append({
            "page": page,
            "files": sizes,
            "excluded": sorted(excluded),
            "total_bytes": total,
            "headroom_bytes": remaining,
            "passed": passed,
            "errors": errors,
        })

    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(page["passed"] for page in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
