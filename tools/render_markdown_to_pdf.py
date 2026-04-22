from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path


CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> Path:
    for path in CHROME_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("No Chrome/Edge executable found.")


def stash_segments(text: str):
    stash: list[str] = []

    def put(value: str) -> str:
        key = f"\x00SEG{len(stash)}\x00"
        stash.append(value)
        return key

    def repl_code(match: re.Match[str]) -> str:
        code = html.escape(match.group(1))
        return put(f"<code>{code}</code>")

    def repl_math(match: re.Match[str]) -> str:
        content = match.group(1).strip()
        return put(rf"\({content}\)")

    text = re.sub(r"`([^`\n]+)`", repl_code, text)
    text = re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)", repl_math, text)
    return text, stash


def restore_segments(text: str, stash: list[str]) -> str:
    for i, seg in enumerate(stash):
        text = text.replace(f"\x00SEG{i}\x00", seg)
    return text


def parse_inline(text: str) -> str:
    text, stash = stash_segments(text)
    text = html.escape(text)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
    text = restore_segments(text, stash)
    return text


def render_markdown(md: str) -> str:
    lines = md.splitlines()
    i = 0
    out: list[str] = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr />")
            i += 1
            continue

        if stripped.startswith("$$"):
            math_lines: list[str] = []
            if stripped != "$$":
                math_lines.append(stripped[2:])
            i += 1
            while i < len(lines):
                cur = lines[i].rstrip()
                if cur.strip().endswith("$$"):
                    end = cur.strip()[:-2]
                    if end:
                        math_lines.append(end)
                    break
                math_lines.append(cur)
                i += 1
            out.append('<div class="math-block">\\[' + "\n".join(math_lines).strip() + r"\]</div>")
            i += 1
            continue

        if stripped.startswith("```"):
            fence = stripped[:3]
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                code_lines.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
            i += 1
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = parse_inline(heading_match.group(2).strip())
            out.append(f"<h{level}>{text}</h{level}>")
            i += 1
            continue

        if re.match(r"^-\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^-\s+", lines[i].strip()):
                items.append("<li>" + parse_inline(re.sub(r"^-\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue

        paragraph_lines = [stripped]
        i += 1
        while i < len(lines):
            cur = lines[i].strip()
            if not cur:
                break
            if cur == "---" or cur.startswith("```") or cur.startswith("$$") or re.match(r"^(#{1,6})\s+", cur) or re.match(r"^-\s+", cur):
                break
            paragraph_lines.append(cur)
            i += 1
        out.append("<p>" + parse_inline(" ".join(paragraph_lines)) + "</p>")

    return "\n".join(out)


def build_html(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <style>
    @page {{
      size: A4;
      margin: 22mm 18mm 22mm 18mm;
    }}
    body {{
      font-family: "Noto Serif CJK SC", "Songti SC", "SimSun", serif;
      color: #111;
      line-height: 1.72;
      font-size: 12pt;
      max-width: 100%;
    }}
    h1, h2, h3, h4 {{
      page-break-after: avoid;
      font-weight: 700;
      line-height: 1.35;
    }}
    h1 {{ font-size: 22pt; text-align: center; margin: 0 0 18pt; }}
    h2 {{ font-size: 16pt; margin: 18pt 0 10pt; }}
    h3 {{ font-size: 14pt; margin: 14pt 0 8pt; }}
    p {{ margin: 0 0 10pt; text-align: justify; }}
    ul {{ margin: 0 0 10pt 1.5em; }}
    li {{ margin: 4pt 0; }}
    hr {{ border: none; border-top: 1px solid #bbb; margin: 14pt 0; }}
    code {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 0.95em;
      background: #f5f5f5;
      padding: 0.08em 0.28em;
      border-radius: 4px;
    }}
    pre {{
      white-space: pre-wrap;
      word-break: break-word;
      background: #f7f7f7;
      border: 1px solid #ddd;
      padding: 10pt;
      border-radius: 6px;
      overflow-wrap: anywhere;
    }}
    .math-block {{
      text-align: center;
      margin: 12pt 0;
    }}
    a {{
      color: inherit;
      text-decoration: none;
    }}
  </style>
  <script>
    window.MathJax = {{
      tex: {{
        inlineMath: [['\\\\(', '\\\\)']],
        displayMath: [['\\\\[', '\\\\]']]
      }},
      svg: {{
        fontCache: 'global'
      }},
      startup: {{
        typeset: false
      }}
    }};
  </script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
</head>
<body>
{body}
<script>
  window.addEventListener('load', function() {{
    if (window.MathJax) {{
      MathJax.typesetPromise().then(function() {{
        document.body.setAttribute('data-render-ready', '1');
      }});
    }} else {{
      document.body.setAttribute('data-render-ready', '1');
    }}
  }});
</script>
</body>
</html>
"""


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print("Usage: python render_markdown_to_pdf.py <input.md> [output.pdf]")
        return 1

    md_path = Path(sys.argv[1]).resolve()
    if not md_path.exists():
        print(f"Input not found: {md_path}")
        return 1

    pdf_path = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else md_path.with_suffix(".pdf")

    work_root = Path(tempfile.mkdtemp(prefix="mdpdf_", dir=str(md_path.parent)))
    html_path = work_root / "render.html"
    temp_pdf_path = work_root / "render.pdf"
    profile_dir = work_root / "browser-profile"
    profile_dir.mkdir(exist_ok=True)

    md_text = md_path.read_text(encoding="utf-8")
    body = render_markdown(md_text)
    title = md_path.stem
    html_text = build_html(title, body)
    html_path.write_text(html_text, encoding="utf-8")

    browser = find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--allow-file-access-from-files",
        "--enable-local-file-accesses",
        "--virtual-time-budget=12000",
        f"--user-data-dir={profile_dir}",
        f"--print-to-pdf={temp_pdf_path}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    pdf_path.write_bytes(temp_pdf_path.read_bytes())
    print(pdf_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
