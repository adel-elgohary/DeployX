"""Shared helpers for the DeployX PDF guide."""
from pathlib import Path
from html import escape

ROOT = Path(r"E:\Documnets\DEPI Project")


def esc(text: str) -> str:
    return escape(text, quote=False)


def code(path, ranges=None, title=None, note=None):
    """Embed a repository file (or line ranges) as a numbered code block.

    ranges: list of (start, end) inclusive; None = whole file.
    """
    p = ROOT / path
    if not p.exists():
        return f'<div class="code missing">الملف غير موجود: {esc(path)}</div>'
    raw = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    lines = raw.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    if ranges is None:
        ranges = [(1, len(lines))]
    body = []
    for i, (a, b) in enumerate(ranges):
        if i:
            body.append('<span class="gap">    ⋯</span>')
        for n in range(max(1, a), min(b, len(lines)) + 1):
            txt = esc(lines[n - 1])
            body.append(f'<span class="line"><span class="ln">{n}</span>{txt if txt.strip() else " "}</span>')
    t = esc(title or path)
    extra = f'<div class="code-note">{note}</div>' if note else ""
    return (
        f'<div class="code"><div class="code-title"><span class="dot"></span>{t}'
        f'<span class="lang">CODE</span></div>{extra}'
        f'<pre><code>{"".join(body)}</code></pre></div>'
    )


def diagram(text, title=None):
    t = f'<div class="diagram-title">{esc(title)}</div>' if title else ""
    return f'<div class="diagram-wrap">{t}<pre class="diagram">{esc(text)}</pre></div>'


def table(headers, rows, cls="", widths=None):
    cols = ""
    if widths:
        cols = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>"
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = []
    for r in rows:
        cells = "".join(f"<td>{c}</td>" for c in r)
        body.append(f"<tr>{cells}</tr>")
    return (
        f'<table class="tbl {cls}">{cols}<thead><tr>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table>'
    )


def callout(kind, title, body):
    icons = {"note": "ℹ️", "tip": "💡", "warn": "⚠️", "danger": "⛔", "ok": "✅", "why": "❓"}
    ic = icons.get(kind, "•")
    return (
        f'<div class="callout {kind}"><div class="callout-title">{ic} {title}</div>'
        f'<div class="callout-body">{body}</div></div>'
    )


def h2(num, title, anchor=None):
    a = f' id="{anchor}"' if anchor else ""
    return f'<h2{a}><span class="num">{num}</span>{title}</h2>'


def h3(title, anchor=None):
    a = f' id="{anchor}"' if anchor else ""
    return f"<h3{a}>{title}</h3>"


def chapter(num, title, subtitle, anchor):
    return (
        f'<section class="chapter" id="{anchor}">'
        f'<div class="chapter-band"><span class="chapter-kicker">الفصل</span>'
        f'<span class="chapter-num">{num}</span>'
        f'<h1>{title}</h1><p class="chapter-sub">{subtitle}</p></div>'
    )


def end_chapter():
    return "</section>"


def p(text, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f"<p{c}>{text}</p>"
