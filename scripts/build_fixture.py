"""Build a throwaway copy with enough content to exercise the public templates."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--zola", default="zola")
    args = parser.parse_args()
    executable = shutil.which(args.zola)
    if not executable:
        parser.error(f"Zola executable not found: {args.zola}")
    executable = Path(executable).resolve()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="zola-fixture-", dir=output.parent) as directory:
        root = Path(directory)
        shutil.copy2(SOURCE / "zola.toml", root)
        for name in ("templates", "static"):
            shutil.copytree(SOURCE / name, root / name)
        for name in ("_index.md", "contact.md", "blog/_index.md", "projects/_index.md"):
            target = root / "content" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / "content" / name, target)

        for number in range(1, 10):
            post = f'''+++
title = "검증용 글 {number}"
slug = "fixture-{number}"
description = "블로그 동작을 검증하기 위한 글입니다."
date = 2024-01-{number:02}
updated = 2024-02-{number:02}
[taxonomies]
tags = ["테스트"]
categories = ["기록"]
+++

## 첫 번째 절 {{#example-section}}

한국어와 English가 함께 있는 본문입니다. `{{{{ literal }}}}`

### 예시 코드

```python
print("hello")
```

## 두 번째 절

[첫 번째 절로 돌아가기](#example-section)
'''
            (root / f"content/blog/fixture-{number}.md").write_text(post, encoding="utf-8")
        (root / "content/projects/fixture.md").write_text(
            '''+++
title = "검증용 프로젝트"
description = "프로젝트 상세 템플릿을 검증합니다."
weight = 1
[extra]
featured = true
purpose = "상세 페이지를 확인합니다."
status = "Experimental"
stack = ["Zola", "CSS"]
period = "2024"
repository = "https://example.test/"
website = "https://example.test/demo"
license = "Apache-2.0"
+++

## 작업 기록

검증용 프로젝트 본문입니다.
''',
            encoding="utf-8",
        )
        contact = root / "content/contact.md"
        with contact.open("a", encoding="utf-8") as stream:
            stream.write("\n\n[검증용 이메일](mailto:verification@example.test)\n")
        subprocess.run(
            [executable, "build", "--output-dir", str(output)],
            cwd=root,
            check=True,
        )


if __name__ == "__main__":
    main()
