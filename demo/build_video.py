#!/usr/bin/env python3
"""Build the DeployX demo video: Arabic narration + real screenshots + designed slides."""
import os, sys, math, json, wave, subprocess, tempfile, textwrap
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from mutagen.mp3 import MP3

ROOT = Path(r"E:\Documnets\DEPI Project")
DEMO = ROOT / "demo"
SHOTS = DEMO / "assets" / "shots"
AUDIO = DEMO / "assets" / "audio"
SLIDES = DEMO / "assets" / "slides"
OUT_MP4 = DEMO / "DeployX-Demo.mp4"
for d in (SHOTS, AUDIO, SLIDES):
    d.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
FPS = 25
SR = 44100
VOICE = "ar-EG-ShakirNeural"

# ---------------- design tokens ----------------
BG      = (7, 11, 22)
PANEL   = (17, 26, 46)
PANEL2  = (23, 35, 60)
ACCENT  = (79, 140, 255)
ACCENT2 = (34, 211, 166)
TEXT    = (232, 238, 252)
MUTED   = (147, 164, 196)
WARN    = (255, 190, 80)
DANGER  = (255, 99, 99)
WHITE   = (255, 255, 255)

FONT_DIR = Path(r"C:\Windows\Fonts")
F_REG  = str(FONT_DIR / "segoeui.ttf")
F_BOLD = str(FONT_DIR / "segoeuib.ttf")
F_SEMI = str(FONT_DIR / "seguisb.ttf")
F_MONO = str(FONT_DIR / "consola.ttf")
F_MONOB= str(FONT_DIR / "consolab.ttf")

def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(F_REG, size)

def ar(t: str) -> str:
    return get_display(arabic_reshaper.reshape(t))

# ---------------- scenes ----------------
SCENES = [
    dict(id="intro", kind="slide", slide="intro", kicker="OVERVIEW",
         title="DeployX",
         narration="أهلاً بيك في DeployX. في الفيديو ده هنعدّي على كل حاجة اتعملت في المشروع، تطبيق بتطبيق، وأداة بأداة، من أول البنية التحتية لحد المراقبة والتنبيهات.",
         min_dur=10),
    dict(id="arch", kind="slide", slide="arch", kicker="ARCHITECTURE",
         title="نظرة عامة على المشروع",
         narration="المشروع تطبيق Django اسمه Readit، شغّال على Amazon EKS جوّه namespace اسمه DeployX. الصورة بتتبني بـ Docker وترفع على ECR، والنشر بيتعمل أوتوماتيك من Jenkins. البنية التحتية كلها بـ Terraform، والمراقبة بـ Prometheus وGrafana، والإنذارات بتوصل على Telegram.",
         min_dur=18),
    dict(id="readit-home", kind="image", image="readit-home.png", kicker="APPLICATION",
         title="Readit — Django على EKS",
         narration="نبدأ بأهم تطبيق: Readit. ده شكله لايف على الـ ALB، الصفحة الرئيسية بتعرض البوستات والكوميونيتيز، والـ static files شغالة، وفيه health endpoint جاهز للـ probes.",
         min_dur=14),
    dict(id="readit-sub", kind="image", image="readit-subreddit.png", kicker="APPLICATION",
         title="Readit — Communities والبحث",
         narration="وندخل جوّه كوميونيتي زي Django، ونستخدم البحث. البيانات محفوظة على EBS volume مربوط بـ PersistentVolumeClaim، والتطبيق شغّال replica واحدة عشان الـ SQLite.",
         min_dur=12),
    dict(id="infra", kind="slide", slide="terminal-infra", kicker="INFRASTRUCTURE AS CODE",
         title="Terraform + Amazon EKS",
         narration="تحت التطبيق، البنية التحتية كلها Infrastructure as Code. Terraform plan بيقول No changes، يعني مفيش drift. والـ EKS cluster فيه نودز جاهزة، وكل الـ pods شغالة من غير أي restarts.",
         min_dur=16),
    dict(id="jenkins", kind="image", image="jenkins-build13.png", kicker="CI/CD",
         title="Jenkins — Pipeline #13",
         narration="على Jenkins، البايبلاين بيعمل tests، وبعدها build للصورة بـ Kaniko، وفحص أمني بـ Trivy، ويرفع على ECR، وبعدين يعمل deploy ويتأكد من الـ health. آخر build رقم 13 نجح بالكامل.",
         min_dur=16),
    dict(id="sonar", kind="slide", slide="sonar", kicker="CODE QUALITY",
         title="SonarQube",
         narration="وفيه كمان SonarQube، أداة تحليل جودة الكود، شغّالة ومتاحة على نفس السيرفر.",
         min_dur=9),
    dict(id="prometheus", kind="image", image="prometheus-targets.png", kicker="MONITORING",
         title="Prometheus — Targets",
         narration="نخش على المراقبة. Prometheus بيعمل scrape لتسعتاشر target، كلهم Up، وفيه مية وأربعة وتلاتين alert rule وستة وتمانين recording rule، من غير أي evaluation errors.",
         min_dur=15),
    dict(id="grafana", kind="image", image="grafana-readit.png", kicker="MONITORING",
         title="Grafana — Readit Dashboard",
         narration="وGrafana بيورينا الداشبورد بتاع Readit: عدد الـ replicas، الـ restarts، استهلاك الـ CPU والذاكرة، الشبكة، وحجم قاعدة البيانات. كل الأرقام دي حقيقية لايف من Prometheus.",
         min_dur=17),
    dict(id="telegram", kind="slide", slide="telegram", kicker="ALERTING",
         title="Alertmanager → Telegram",
         narration="والإنذارات بتتوجه لـ Alertmanager. أي warning أو critical بيوصل على Telegram فورًا، مع إشعار تاني لما المشكلة تتحل. وجرّبناها بإنذار حقيقي، والإرسال نجح من غير أي فشل.",
         min_dur=15),
    dict(id="closing", kind="slide", slide="closing", kicker="SECURITY & DELIVERY",
         title="جاهز للتسليم",
         narration="وفي الآخر الأمان: قفلنا بورت Jenkins على العالم وخليها من الـ IPs المسموحة بس، وباسورد Grafana اتقوّى، والـ Terraform مفيش فيه أي drift. المشروع كده كامل من الأول للآخر. شكرًا لمتابعتك.",
         min_dur=14),
]

# ---------------- text helpers ----------------
def wrap_rtl(text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if fnt.getlength(ar(trial)) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_rtl(d, text, fnt, fill, box, align="right", spacing=1.25, max_lines=None):
    x0, y0, x1, y1 = box
    lines = wrap_rtl(text, fnt, x1 - x0)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip() + "…"
    lh = int(fnt.size * spacing)
    total = lh * len(lines)
    y = y0 + max(0, ((y1 - y0) - total) // 2)
    for ln in lines:
        s = ar(ln)
        w = fnt.getlength(s)
        x = x1 - w if align == "right" else (x0 + (x1 - x0 - w) // 2 if align == "center" else x0)
        d.text((x, y), s, font=fnt, fill=fill)
        y += lh

def draw_ltr(d, text, fnt, fill, xy, anchor="la"):
    d.text(xy, text, font=fnt, fill=fill, anchor=anchor)

def gradient_bg():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # radial glows
    glow = Image.new("RGB", (W, H), BG)
    gd = ImageDraw.Draw(glow)
    for cx, cy, r, col in [(300, 120, 700, (18, 40, 90)), (1650, 900, 800, (10, 55, 70)), (1100, -100, 600, (25, 30, 80))]:
        for i in range(r, 0, -8):
            a = int(28 * (1 - i / r))
            gd.ellipse([cx - i, cy - i, cx + i, cy + i], fill=(col[0]*a//28, col[1]*a//28, col[2]*a//28))
    img = Image.blend(img, glow, 0.55)
    # grid
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 8), width=1)
    for y in range(0, H, 64):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 8), width=1)
    return img

def rounded(d, box, r, fill=None, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def pill(d, x, y, text, fnt, fg=TEXT, bg=(255,255,255,18), padx=22, pady=10):
    w = fnt.getlength(text)
    h = fnt.size + pady * 2
    rounded(d, [x, y, x + w + padx * 2, y + h], h // 2, fill=bg)
    d.text((x + padx, y + pady - 2), text, font=fnt, fill=fg)
    return w + padx * 2

def header_overlay(kicker, title):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")
    # translucent gradient bar so overlaid titles stay readable on screenshots
    for y in range(0, 168):
        a = int(165 * (1 - y / 168))
        d.line([(0, y), (W, y)], fill=(5, 9, 18, a))
    f_logo = font(F_BOLD, 44)
    f_k = font(F_SEMI, 22)
    f_t = font(F_BOLD, 40)
    # logo mark
    d.rounded_rectangle([70, 52, 128, 110], radius=16, fill=ACCENT)
    d.text((84, 60), "D", font=font(F_BOLD, 38), fill=(255,255,255))
    d.text((146, 56), "DeployX", font=f_logo, fill=TEXT)
    d.text((146, 104), kicker, font=f_k, fill=ACCENT2)
    # title right aligned
    draw_rtl(d, title, f_t, TEXT, (900, 52, W - 70, 130), align="right")
    # separator
    d.line([(70, 150), (W - 70, 150)], fill=(255, 255, 255, 22), width=2)
    return ov

def header(img, kicker, title):
    ov = header_overlay(kicker, title)
    out = img.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")

def footer(img, idx, total, progress):
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(70, H - 62), (W - 70, H - 62)], fill=(255, 255, 255, 16), width=2)
    w = int((W - 140) * progress)
    if w > 0:
        d.line([(70, H - 62), (70 + w, H - 62)], fill=ACCENT, width=4)
    f = font(F_SEMI, 20)
    d.text((70, H - 46), f"DeployX  ·  {idx:02d}/{total:02d}", font=f, fill=MUTED)
    d.text((W - 70, H - 46), "github.com/adel-elgohary/DeployX", font=f, fill=MUTED, anchor="ra")
    return img

# ---------------- slides ----------------
def slide_intro():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    # big logo
    d.rounded_rectangle([140, 300, 300, 460], radius=40, fill=ACCENT)
    d.text((182, 322), "D", font=font(F_BOLD, 110), fill=WHITE)
    d.text((340, 300), "DeployX", font=font(F_BOLD, 120), fill=TEXT)
    d.text((344, 452), "Django Readit  ·  Amazon EKS  ·  Observability", font=font(F_SEMI, 40), fill=ACCENT2)
    # pills
    x, y = 340, 540
    for t in ["Terraform", "EKS", "ECR", "Jenkins", "Prometheus", "Grafana", "Telegram"]:
        w = pill(d, x, y, t, font(F_SEMI, 26), fg=TEXT, bg=(255,255,255,20))
        x += w + 14
        if x > 1500:
            x = 340; y += 62
    # sidebar stats
    stats = [("19/19", "Prometheus targets"), ("134 + 86", "alert + recording rules"), ("#13", "Jenkins build SUCCESS")]
    y2 = 700
    for big, small in stats:
        d.text((340, y2), big, font=font(F_BOLD, 44), fill=ACCENT2)
        d.text((340 + font(F_BOLD, 44).getlength(big) + 24, y2 + 12), small, font=font(F_SEMI, 26), fill=MUTED)
        y2 += 62
    # right decorative panel
    rounded(d, [1180, 250, 1800, 820], 34, fill=(255,255,255,10), outline=(255,255,255,26), width=2)
    d.text((1230, 300), "FULL STACK DEMO", font=font(F_SEMI, 26), fill=ACCENT)
    lines = ["Infrastructure as Code", "CI/CD with Jenkins", "Container on EKS", "Live monitoring", "Telegram alerting"]
    yy = 380
    for ln in lines:
        d.ellipse([1230, yy + 8, 1248, yy + 26], fill=ACCENT2)
        d.text((1268, yy), ln, font=font(F_SEMI, 30), fill=TEXT)
        yy += 72
    return img

def slide_arch():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    def box(x, y, w, h, title, sub, col=ACCENT):
        rounded(d, [x, y, x+w, y+h], 22, fill=PANEL, outline=col, width=2)
        d.text((x+22, y+18), title, font=font(F_BOLD, 30), fill=TEXT)
        d.text((x+22, y+62), sub, font=font(F_SEMI, 20), fill=MUTED)
    def arrow(x1, y1, x2, y2):
        d.line([(x1, y1), (x2, y2)], fill=(255,255,255,70), width=3)
        # arrow head
        import math
        ang = math.atan2(y2-y1, x2-x1)
        L = 14
        d.polygon([(x2, y2),
                   (x2 - L*math.cos(ang-0.4), y2 - L*math.sin(ang-0.4)),
                   (x2 - L*math.cos(ang+0.4), y2 - L*math.sin(ang+0.4))], fill=(255,255,255,90))
    # row 1
    box(90, 220, 360, 110, "Terraform", "IaC · VPC · EKS · IAM · ECR", ACCENT)
    arrow(455, 275, 545, 275)
    box(550, 220, 380, 110, "Amazon EKS", "2 nodes · namespace deployx", ACCENT2)
    arrow(935, 275, 1025, 275)
    box(1030, 220, 380, 110, "ECR", "devops27/reddit-clone", WARN)
    arrow(1415, 275, 1505, 275)
    box(1510, 220, 320, 110, "Readit", "Django · 1 replica · EBS", ACCENT)
    # row 2 CI/CD
    box(90, 430, 360, 110, "Jenkins", "tests · Kaniko · Trivy", ACCENT)
    arrow(455, 485, 545, 485)
    box(550, 430, 380, 110, "Build & Scan", "image + security scan", WARN)
    arrow(935, 485, 1025, 485)
    box(1030, 430, 380, 110, "Deploy", "kubectl set image + health", ACCENT2)
    arrow(1415, 485, 1505, 485)
    box(1510, 430, 320, 110, "ALB", "shared ingress", ACCENT)
    # row 3 monitoring
    box(90, 640, 360, 110, "Prometheus", "19/19 targets up", ACCENT2)
    arrow(455, 695, 545, 695)
    box(550, 640, 380, 110, "Grafana", "13-panel dashboard", WARN)
    arrow(935, 695, 1025, 695)
    box(1030, 640, 380, 110, "Alertmanager", "warning + critical", DANGER)
    arrow(1415, 695, 1505, 695)
    box(1510, 640, 320, 110, "Telegram", "instant alerts", ACCENT)
    # labels
    d.text((96, 180), "INFRASTRUCTURE", font=font(F_MONOB, 22), fill=ACCENT)
    d.text((96, 390), "DELIVERY", font=font(F_MONOB, 22), fill=ACCENT)
    d.text((96, 600), "OBSERVABILITY", font=font(F_MONOB, 22), fill=ACCENT)
    return img

def slide_terminal_infra():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    # terminal window
    x0, y0, x1, y1 = 110, 210, 1810, 900
    rounded(d, [x0, y0, x1, y1], 22, fill=(10, 15, 28), outline=(255,255,255,30), width=2)
    d.rounded_rectangle([x0, y0, x1, y0+52], radius=22, fill=(20, 28, 48))
    d.rectangle([x0, y0+30, x1, y0+52], fill=(20, 28, 48))
    for i, c in enumerate([(255,95,86),(255,189,46),(39,201,63)]):
        d.ellipse([x0+22+i*30, y0+16, x0+42+i*30, y0+36], fill=c)
    d.text((x0+140, y0+13), "deployx@ops  —  terraform + kubectl", font=font(F_MONO, 22), fill=MUTED)

    lines = [
        ("$ terraform plan -detailed-exitcode", MUTED),
        ("No changes. Your infrastructure matches the configuration.", ACCENT2),
        ("$ kubectl get nodes", MUTED),
        ("ip-10-0-1-184   Ready   <none>   v1.36.5-eks", TEXT),
        ("ip-10-0-2-145   Ready   <none>   v1.36.5-eks", TEXT),
        ("$ kubectl get pods -n deployx", MUTED),
        ("readit-777547cc66-4k2xc   1/1   Running   0 restarts", ACCENT2),
        ("$ kubectl get pvc -n deployx", MUTED),
        ("readit-data   Bound   1Gi   RWO   gp2", TEXT),
        ("$ git log --oneline -1", MUTED),
        ("c62ce73 docs(monitoring): record live Telegram alert delivery", WARN),
    ]
    f = font(F_MONO, 30)
    y = y0 + 92
    for txt, col in lines:
        d.text((x0 + 46, y), txt, font=f, fill=col)
        y += 60
    return img

def slide_telegram():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    # phone / chat card
    x0, y0, x1, y1 = 620, 220, 1300, 880
    rounded(d, [x0, y0, x1, y1], 34, fill=PANEL, outline=(255,255,255,30), width=2)
    d.rounded_rectangle([x0, y0, x1, y0+86], radius=34, fill=(28, 42, 70))
    d.rectangle([x0, y0+50, x1, y0+86], fill=(28, 42, 70))
    d.ellipse([x0+26, y0+20, x0+72, y0+66], fill=ACCENT)
    d.text((x0+40, y0+28), "D", font=font(F_BOLD, 26), fill=WHITE)
    d.text((x0+88, y0+22), "DeployX Alerts", font=font(F_BOLD, 30), fill=TEXT)
    d.text((x0+88, y0+56), "bot · @goh3ry_bot", font=font(F_SEMI, 19), fill=ACCENT2)
    # messages
    def bubble(y, title, lines, col):
        bw = 560
        bh = 74 + 34*len(lines)
        bx0 = x0 + 30
        rounded(d, [bx0, y, bx0+bw, y+bh], 18, fill=PANEL2)
        d.text((bx0+22, y+16), title, font=font(F_BOLD, 24), fill=col)
        yy = y + 52
        for ln in lines:
            d.text((bx0+22, yy), ln, font=font(F_SEMI, 20), fill=TEXT)
            yy += 34
    bubble(350, "WARNING  ·  DeployXTelegramTest", ["Namespace: deployx", "DeployX test alert", "Alertmanager → Telegram delivery verified"], WARN)
    bubble(590, "RESOLVED", ["The alert has been resolved.", "send_resolved: true"], ACCENT2)
    # evidence card
    rounded(d, [1360, 300, 1790, 620], 26, fill=(255,255,255,10), outline=(255,255,255,26), width=2)
    d.text((1390, 330), "DELIVERY EVIDENCE", font=font(F_MONOB, 22), fill=ACCENT)
    ev = [("notifications_total", "1"), ("failed_total", "0"), ("receiver", "telegram")]
    yy = 390
    for k, v in ev:
        d.text((1390, yy), k, font=font(F_MONO, 24), fill=MUTED)
        d.text((1780, yy), v, font=font(F_MONOB, 26), fill=ACCENT2, anchor="ra")
        yy += 66
    return img

def slide_closing():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    d.text((140, 230), "Delivered.", font=font(F_BOLD, 96), fill=TEXT)
    d.text((144, 350), "End-to-end, verified live.", font=font(F_SEMI, 40), fill=ACCENT2)
    items = [
        ("Terraform", "0 drift · 0.0.0.0/0 removed from Jenkins"),
        ("EKS", "2 nodes Ready · all pods Running · 0 restarts"),
        ("CI/CD", "Jenkins #13 SUCCESS · ECR build-13"),
        ("Application", "Readit live · health 200 · static 200"),
        ("Monitoring", "19/19 targets · 0 eval errors · 13-panel dashboard"),
        ("Alerting", "Alertmanager → Telegram · 1 sent · 0 failed"),
    ]
    y = 460
    for k, v in items:
        rounded(d, [140, y, 1780, y+80], 16, fill=(255,255,255,9), outline=(255,255,255,20), width=1)
        d.ellipse([172, y+30, 194, y+52], fill=ACCENT2)
        d.text((220, y+18), k, font=font(F_BOLD, 30), fill=TEXT)
        d.text((520, y+22), v, font=font(F_SEMI, 26), fill=MUTED)
        y += 94
    return img

def slide_sonar():
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")

    # ---- right: framed live System Info screenshot ----
    shot_path = SHOTS / "sonarqube-system.png"
    if shot_path.exists():
        src = Image.open(shot_path).convert("RGB")
        bw, bh = 860, 790
        sc = min(bw / src.width, bh / src.height)
        nw, nh = int(src.width * sc), int(src.height * sc)
        im = src.resize((nw, nh), Image.LANCZOS)
        mask = Image.new("L", (nw, nh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, nw, nh], radius=16, fill=255)
        frame = Image.new("RGB", (nw, nh), PANEL)
        frame.paste(im, (0, 0), mask)
        x = 1000 + (bw - nw) // 2
        y = 200 + (bh - nh) // 2
        img.paste(frame, (x, y), mask)
        d2 = ImageDraw.Draw(img, "RGBA")
        d2.rounded_rectangle([x - 5, y - 5, x + nw + 5, y + nh + 5], radius=20,
                             outline=(255, 255, 255, 46), width=3)
        d2.text((x, y + nh + 18), "System Info  —  live", font=font(F_MONOB, 20), fill=MUTED)

    # ---- left: facts ----
    d.text((120, 205), "SonarQube", font=font(F_BOLD, 68), fill=TEXT)
    d.text((122, 292), "Code Quality", font=font(F_SEMI, 34), fill=ACCENT2)
    d.rounded_rectangle([120, 360, 300, 428], radius=18, fill=(20, 60, 48))
    d.ellipse([144, 380, 164, 400], fill=ACCENT2)
    d.text((178, 374), "UP", font=font(F_BOLD, 34), fill=ACCENT2)
    rows = [
        ("Version", "9.9.8 (build 100196)"),
        ("Edition", "Community"),
        ("Runtime", "Docker on Jenkins EC2"),
        ("Endpoint", "44.218.200.38:9000"),
        ("Purpose", "static code analysis"),
    ]
    y = 470
    for k, v in rows:
        d.text((122, y), k, font=font(F_SEMI, 26), fill=MUTED)
        d.text((122, y + 34), v, font=font(F_BOLD, 28), fill=TEXT)
        y += 92
    return img

SLIDE_BUILDERS = {
    "intro": slide_intro,
    "arch": slide_arch,
    "terminal-infra": slide_terminal_infra,
    "telegram": slide_telegram,
    "sonar": slide_sonar,
    "closing": slide_closing,
}

def slide_placeholder(tool):
    img = gradient_bg()
    d = ImageDraw.Draw(img, "RGBA")
    rounded(d, [360, 340, 1560, 760], 34, fill=PANEL, outline=(255,255,255,30), width=2)
    draw_rtl(d, f"لقطة {tool} غير متاحة", font(F_BOLD, 56), TEXT, (420, 400, 1500, 560), "center")
    draw_rtl(d, "تم استبدالها بشريحة توضيحية", font(F_SEMI, 30), MUTED, (420, 560, 1500, 680), "center")
    return img

def build_slide(scene):
    key = scene.get("slide")
    fn = SLIDE_BUILDERS.get(key)
    if fn:
        img = fn()
    else:
        img = slide_placeholder(key or scene["id"])
    img = header(img, scene["kicker"], scene["title"])
    return img

# ---------------- narration ----------------
def tts_path(scene):
    return AUDIO / f"{scene['id']}.mp3"

async def gen_tts(scene):
    path = tts_path(scene)
    if path.exists() and path.stat().st_size > 1000:
        return path
    comm = edge_tts.Communicate(scene["narration"], VOICE, rate="+4%")
    await comm.save(str(path))
    return path

def audio_duration(path):
    return MP3(str(path)).info.length

def mp3_to_pcm(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-v", "error", "-i", str(path), "-f", "s16le", "-acodec", "pcm_s16le",
           "-ac", "2", "-ar", str(SR), "-"]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.int16).reshape(-1, 2)

# ---------------- frame generation ----------------
def cover_resize(img, w, h, zoom=1.0):
    iw, ih = img.size
    scale = max(w / iw, h / ih) * zoom
    nw, nh = int(iw * scale + 0.5), int(ih * scale + 0.5)
    im = img.resize((nw, nh), Image.BILINEAR)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return im.crop((left, top, left + w, top + h))

def split_chunks(text, max_len=95):
    import re
    parts = re.split(r'(?<=[،.؟!])\s+', text)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if len(p) <= max_len:
            out.append(p)
        else:
            # split by words
            cur = ""
            for w in p.split():
                if len(cur) + len(w) + 1 <= max_len:
                    cur = (cur + " " + w).strip()
                else:
                    if cur: out.append(cur)
                    cur = w
            if cur: out.append(cur)
    return out or [text]

def subtitle_strip(text, fnt):
    pad = 40
    lines = wrap_rtl(text, fnt, W - 340)
    lh = int(fnt.size * 1.35)
    h = len(lines) * lh + pad * 2
    strip = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(strip, "RGBA")
    # gradient panel
    for i in range(h):
        a = int(190 * (0.35 + 0.65 * i / max(1, h - 1)))
        d.line([(0, i), (W, i)], fill=(4, 8, 18, a))
    for i, ln in enumerate(lines):
        s = ar(ln)
        w = fnt.getlength(s)
        x = W - 120 - w
        d.text((x + 2, pad + i * lh + 2), s, font=fnt, fill=(0, 0, 0, 180))
        d.text((x, pad + i * lh), s, font=fnt, fill=(245, 248, 255, 255))
    return strip

def render(scene_imgs, timelines, audio_pcm):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    out_tmp = DEMO / "assets" / "video_no_audio.mp4"
    cmd = [ff, "-y", "-v", "warning",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           str(out_tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    f_sub = font(F_SEMI, 44)
    f_kick = font(F_SEMI, 22)
    total = len(timelines)
    # pre-build subtitle strips per chunk
    all_strips = {}
    for ti, tl in enumerate(timelines):
        for ci, ch in enumerate(tl["chunks"]):
            key = (ti, ci)
            all_strips[key] = subtitle_strip(ch["text"], f_sub)

    t_global = 0.0
    total_dur = sum(tl["duration"] for tl in timelines)
    for ti, tl in enumerate(timelines):
        base = scene_imgs[ti]
        dur = tl["duration"]
        nframes = int(round(dur * FPS))
        img_src = base
        is_photo = tl["photo"]
        # pre-scale base
        if is_photo:
            cover = cover_resize(img_src, W, H, 1.0)
        else:
            cover = img_src
        chunk_idx = 0
        chunk_end = tl["chunks"][0]["end"] if tl["chunks"] else dur
        for fi in range(nframes):
            t = fi / FPS
            if is_photo:
                z = 1.02 + 0.06 * (t / max(dur, 0.001))
                frame = cover_resize(img_src, W, H, z)
            else:
                frame = cover.copy()
            # fade in/out
            fade = 0.35
            if t < fade:
                a = t / fade
                frame = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), frame, a)
            elif t > dur - fade:
                a = max(0.0, (dur - t) / fade)
                frame = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), frame, a)
            # subtitle
            while chunk_idx < len(tl["chunks"]) - 1 and t >= tl["chunks"][chunk_idx]["end"]:
                chunk_idx += 1
            if tl["chunks"]:
                strip = all_strips[(ti, chunk_idx)]
                y = H - strip.height - 78
                frame.paste(strip, (0, y), strip)
            # footer progress
            frame = footer(frame, ti + 1, total, (t_global + t) / total_dur)
            arr = np.asarray(frame, dtype=np.uint8)
            proc.stdin.write(arr.tobytes())
        t_global += dur
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg video encode failed")
    return out_tmp

def build_audio(timelines):
    parts = []
    for tl in timelines:
        lead = int(tl["lead"] * SR)
        tail = int(tl["tail"] * SR)
        pcm = tl["pcm"]
        parts.append(np.zeros((lead, 2), dtype=np.int16))
        parts.append(pcm)
        parts.append(np.zeros((tail, 2), dtype=np.int16))
    audio = np.concatenate(parts, axis=0)
    # pad/trim to video length
    target = int(round(sum(tl["duration"] for tl in timelines) * SR))
    if len(audio) < target:
        audio = np.concatenate([audio, np.zeros((target - len(audio), 2), dtype=np.int16)])
    else:
        audio = audio[:target]
    wav_path = DEMO / "assets" / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(audio.tobytes())
    return wav_path

def mux(video, audio, out):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-v", "warning", "-i", str(video), "-i", str(audio),
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    subprocess.check_call(cmd)
    return out

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    # TTS
    for s in SCENES:
        await gen_tts(s)
        print(f"TTS {s['id']}: {audio_duration(tts_path(s)):.2f}s", flush=True)
    if mode == "tts":
        return

    timelines = []
    for s in SCENES:
        nar = audio_duration(tts_path(s))
        lead, tail = 0.55, 0.75
        dur = max(s["min_dur"], lead + nar + tail)
        extra = dur - (lead + nar + tail)
        # chunk timings across narration window
        chunks = split_chunks(s["narration"])
        total_chars = sum(len(c) for c in chunks) or 1
        t0 = lead
        cl = []
        for c in chunks:
            cd = nar * (len(c) / total_chars)
            cl.append({"text": c, "start": t0, "end": t0 + cd})
            t0 += cd
        timelines.append(dict(scene=s, duration=dur, lead=lead, tail=tail + extra,
                              pcm=mp3_to_pcm(tts_path(s)), chunks=cl,
                              photo=(s["kind"] == "image")))
        print(f"SCENE {s['id']}: nar={nar:.2f}s dur={dur:.2f}s chunks={len(chunks)}", flush=True)

    # build images
    scene_imgs = []
    for tl in timelines:
        s = tl["scene"]
        if s["kind"] == "image":
            p = SHOTS / s["image"]
            if p.exists():
                img = Image.open(p).convert("RGB")
            else:
                img = build_slide({**s, "slide": s["id"]})
                tl["photo"] = False
        else:
            img = build_slide(s)
        # header for photo scenes
        if tl["photo"]:
            img = header(img, s["kicker"], s["title"])
        scene_imgs.append(img)

    video = render(scene_imgs, timelines, None)
    wav = build_audio(timelines)
    out = mux(video, wav, OUT_MP4)
    print("OUTPUT", out, flush=True)
    print("SIZE", os.path.getsize(out), flush=True)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
