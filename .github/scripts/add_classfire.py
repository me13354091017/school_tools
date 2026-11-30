# -*- coding: utf-8 -*-
"""把 ClassFire 加入「班级管理」栅目，并配图标。"""
import pathlib
import subprocess
import sys
import urllib.request

ICON_URL = "https://raw.githubusercontent.com/QianKunBoss/ClassFire/main/docs/favicon.ico"
ICON_PATH = pathlib.Path("assets/icons/qiankunboss__classfire.webp")
ICON_REF = "assets/icons/qiankunboss__classfire.webp"

CARD_ANCHOR = """            <div class="tool-card">
                <div class="tool-info">
                    <div class="tool-name">Class-Scoring-Program</div>
                    <div class="tool-desc">班级个人积分记录</div>
                </div>
                <a class="project-btn" href="https://github.com/andycey/Class-Scoring-Program" target="_blank">项目地址</a>
            </div>"""

NEW_CARD = CARD_ANCHOR + """
            <div class="tool-card">
                <div class="tool-info">
                    <div class="tool-name">ClassFire</div>
                    <div class="tool-desc">多校分级的班级操行分管理系统，含积分追踪、座位表与开放 API</div>
                </div>
                <a class="project-btn" href="https://github.com/QianKunBoss/ClassFire" target="_blank">项目地址</a>
            </div>"""

ICON_ANCHOR = "    const repositoryIcons = {\n"
ICON_ENTRY = '        "qiankunboss/classfire": "{}",\n'.format(ICON_REF)


def build_icon():
    ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path("/tmp/classfire.ico")
    req = urllib.request.Request(ICON_URL, headers={"User-Agent": "icon-fetch"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        tmp.write_bytes(resp.read())
    print("downloaded {} bytes".format(tmp.stat().st_size))
    subprocess.run(["convert", str(tmp), "-resize", "128x128", "-background", "none",
                    "-gravity", "center", "-extent", "128x128", "-strip", "-quality", "92",
                    str(ICON_PATH)], check=True, capture_output=True, timeout=90)
    size = subprocess.run(["identify", "-format", "%wx%h %b", str(ICON_PATH)],
                          capture_output=True, text=True).stdout
    print("icon:", ICON_PATH.name, size)


def main():
    hp = pathlib.Path("index.html")
    html = hp.read_text(encoding="utf-8")

    if "qiankunboss/classfire" in html:
        print("already patched, skip")
        return

    n = html.count(CARD_ANCHOR)
    if n != 1:
        raise SystemExit("card anchor hit {} times".format(n))
    html = html.replace(CARD_ANCHOR, NEW_CARD, 1)
    print("card inserted after Class-Scoring-Program")

    n = html.count(ICON_ANCHOR)
    if n != 1:
        raise SystemExit("icons anchor hit {} times".format(n))
    html = html.replace(ICON_ANCHOR, ICON_ANCHOR + ICON_ENTRY, 1)
    print("icon mapping added")

    build_icon()
    hp.write_text(html, encoding="utf-8")
    print("done: cards={} icon_entry={}".format(
        html.count('class="tool-card"'), html.count("qiankunboss/classfire")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FATAL", type(exc).__name__, exc)
        sys.exit(1)
