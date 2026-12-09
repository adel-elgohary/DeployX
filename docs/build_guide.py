#!/usr/bin/env python3
"""Assemble the DeployX Arabic guide and print it to PDF with Chromium."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "guide"))

MODULES = [
    "part0_intro",
    "part0_overview",
    "part1_app",
    "part2_docker",
    "part3_kubernetes",
    "part4_terraform",
    "part5_jenkins",
    "part6_sonar",
    "part7_monitoring",
    "part8_video",
    "part9_troubleshooting",
    "part10_security",
    "part11_runbook",
    "part12_final",
    "part13_appendix",
]

BODY = []
for name in MODULES:
    mod = __import__(name)
    BODY.append(mod.HTML)

css = (HERE / "guide" / "style.css").read_text(encoding="utf-8")

HTML = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>DeployX — الدليل الكامل</title>
<style>{css}</style>
</head>
<body>
{''.join(BODY)}
</body>
</html>"""

out_html = HERE / "DeployX-Full-Guide.html"
out_html.write_text(HTML, encoding="utf-8")
print("HTML", out_html, len(HTML), "chars")

from playwright.sync_api import sync_playwright

footer = """
<div style="width:100%;font-family:'Segoe UI',Tahoma,Arial,sans-serif;font-size:7.5pt;color:#7b8aa1;padding:0 14mm;display:flex;justify-content:space-between;direction:rtl;">
  <span>DeployX — الدليل الكامل · من كود Django إلى EKS والمراقبة</span>
  <span style="direction:ltr;">Page <span class="pageNumber"></span> / <span class="totalPages"></span></span>
</div>
"""
header = """
<div style="width:100%;font-family:'Segoe UI',Tahoma,Arial,sans-serif;font-size:7pt;color:#a4b0c2;padding:0 14mm;display:flex;justify-content:space-between;direction:rtl;">
  <span>DevOps-Project-27 · DeployX</span>
  <span style="direction:ltr;">github.com/adel-elgohary/DeployX</span>
</div>
"""

out_pdf = HERE / "DeployX-Full-Guide.pdf"
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1200, "height": 1600})
    page.goto(out_html.as_uri(), wait_until="load")
    page.emulate_media(media="print")
    page.evaluate("document.fonts.ready")
    page.pdf(
        path=str(out_pdf),
        format="A4",
        print_background=True,
        display_header_footer=True,
        header_template=header,
        footer_template=footer,
        margin={"top": "16mm", "bottom": "17mm", "left": "14mm", "right": "14mm"},
        prefer_css_page_size=True,
    )
    browser.close()

from pypdf import PdfReader

r = PdfReader(str(out_pdf))
print("PDF", out_pdf)
print("PAGES", len(r.pages))
print("SIZE_MB", round(out_pdf.stat().st_size / 1024 / 1024, 2))
