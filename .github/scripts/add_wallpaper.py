# -*- coding: utf-8 -*-
"""把 WallpaperController 加入「桌面皮肤与小部件」栏目，并配图标。"""
import pathlib
import subprocess
import sys
import urllib.request

ICON_URL = "https://raw.githubusercontent.com/jin-ct/WallpaperController/main/resources/icon.ico"
ICON_PATH = pathlib.Path("assets/icons/jin-ct__wallpapercontroller.webp")
ICON_REF = "assets/icons/jin-ct__wallpapercontroller.webp"

CARD_ANCHOR = """            <div class="tool-card">
                <div class="tool-info">
                    <div class="tool-name">阑山桌面</div>
                    <div class="tool-desc">组件化桌面</div>
                </div>
                <a class="project-btn" href="https://github.com/wwiinnddyy/LanMountainDesktop" target="_blank">项目地址</a>
            </div>"""

NEW_CARD = CARD_ANCHOR + """
            <div class="tool-card">
                <div class="tool-info">
                    <div class="tool-name">WallpaperController</div>
                    <div class="tool-desc">按倒计时天数自动换壁纸</div>
                </div>
                <a class="project-btn" href="https://github.com/jin-ct/WallpaperController" target="_blank">项目地址</a>
            </div>"""

ICON_ANCHOR = "    const repositoryIcons = {\n"
ICON_ENTRY = '        "jin-ct/wallpapercontroller": "{}",\n'.format(ICON_REF)


def build_icon():
    ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path("/tmp/wallpaper.ico")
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

    if "jin-ct/wallpapercontroller" in html:
        print("already patched, skip")
        return

    n = html.count(CARD_ANCHOR)
    if n != 1:
        raise SystemExit("card anchor hit {} times".format(n))
    html = html.replace(CARD_ANCHOR, NEW_CARD, 1)
    print("card inserted after LanMountainDesktop")

    n = html.count(ICON_ANCHOR)
    if n != 1:
        raise SystemExit("icons anchor hit {} times".format(n))
    html = html.replace(ICON_ANCHOR, ICON_ANCHOR + ICON_ENTRY, 1)
    print("icon mapping added")

    build_icon()
    hp.write_text(html, encoding="utf-8")
    print("done: cards={} icon_entry={}".format(
        html.count('class="tool-card"'), html.count("jin-ct/wallpapercontroller")))
    print("div open/close: {} / {}".format(html.count("<div"), html.count("</div>")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FATAL", type(exc).__name__, exc)
        sys.exit(1)
