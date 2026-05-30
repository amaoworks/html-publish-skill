#!/usr/bin/env python3
"""Generate an index.html portal for published HTML directories."""

from __future__ import annotations

import argparse
import html
from datetime import datetime, timezone
from pathlib import Path


MANAGED_MARKER = "html-publish:managed-index"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nginx_root", help="Directory served as the nginx root")
    parser.add_argument("domain", help="Domain name without protocol")
    parser.add_argument(
        "--title",
        default="Published HTML",
        help="Title shown on the portal page",
    )
    parser.add_argument(
        "--output",
        default="index.html",
        help="Index filename to write inside nginx_root",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing non-managed output file",
    )
    return parser.parse_args()


def is_publish_entry(path: Path, output_name: str) -> bool:
    if path.name.startswith(".") or path.name == output_name:
        return False
    if not path.is_dir():
        return False

    index_file = path / "index.html"
    if index_file.exists():
        return True

    try:
        return any(child.suffix.lower() == ".html" for child in path.iterdir() if child.is_file())
    except OSError:
        return False


def build_html(root: Path, domain: str, title: str, entries: list[Path]) -> str:
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    escaped_title = html.escape(title)
    escaped_domain = html.escape(domain)

    rows = []
    for entry in entries:
        stat = entry.stat()
        updated = datetime.fromtimestamp(stat.st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        name = entry.name
        href = f"./{html.escape(name, quote=True)}/"
        rows.append(
            "        <li>"
            f"<a href=\"{href}\">{html.escape(name)}</a>"
            f"<span>{html.escape(updated)}</span>"
            "</li>"
        )

    if rows:
        listing = "\n".join(rows)
    else:
        listing = '        <li class="empty">No published pages yet.</li>'

    return f"""<!doctype html>
<!-- {MANAGED_MARKER} -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escaped_title}</title>
  <style>
    :root {{
      color-scheme: light;
      font-family: Arial, Helvetica, sans-serif;
      background: #f6f7f9;
      color: #20242a;
    }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: start center;
    }}
    main {{
      width: min(920px, calc(100% - 32px));
      margin: 48px auto;
    }}
    header {{
      margin-bottom: 24px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 32px;
      line-height: 1.2;
    }}
    p {{
      margin: 0;
      color: #5b6472;
      line-height: 1.5;
    }}
    ul {{
      list-style: none;
      margin: 0;
      padding: 0;
      border: 1px solid #dce1e8;
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
    }}
    li {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      padding: 14px 18px;
      border-bottom: 1px solid #edf0f4;
    }}
    li:last-child {{
      border-bottom: 0;
    }}
    a {{
      color: #175cd3;
      font-weight: 700;
      text-decoration: none;
      overflow-wrap: anywhere;
    }}
    a:hover {{
      text-decoration: underline;
    }}
    span {{
      color: #687386;
      white-space: nowrap;
      font-size: 14px;
    }}
    .empty {{
      color: #687386;
    }}
    footer {{
      margin-top: 18px;
      color: #687386;
      font-size: 13px;
    }}
    @media (max-width: 640px) {{
      main {{
        margin: 28px auto;
      }}
      li {{
        align-items: flex-start;
        flex-direction: column;
        gap: 6px;
      }}
      span {{
        white-space: normal;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>{escaped_title}</h1>
      <p>Available pages under {escaped_domain}.</p>
    </header>
    <ul>
{listing}
    </ul>
    <footer>Generated from {html.escape(str(root))} at {html.escape(generated_at)}.</footer>
  </main>
</body>
</html>
"""


def main() -> int:
    args = parse_args()
    root = Path(args.nginx_root).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"nginx_root does not exist or is not a directory: {root}")

    entries = sorted(
        (path for path in root.iterdir() if is_publish_entry(path, args.output)),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    output_path = root / args.output
    if output_path.exists() and not args.force:
        existing = output_path.read_text(encoding="utf-8", errors="replace")
        if MANAGED_MARKER not in existing:
            raise SystemExit(
                f"refusing to overwrite non-managed file: {output_path}. "
                "Use --force to replace it or --output to write a different portal file."
            )

    output_path.write_text(build_html(root, args.domain, args.title, entries), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
