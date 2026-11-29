# -*- coding: utf-8 -*-
"""修复站点应用图标：分辨率升级、留白收紧、消除加载闪烁。"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import pathlib

API = "https://api.github.com"
TOKEN = os.environ.get("GH_TOKEN", "")
ICONS = pathlib.Path("assets/icons")

REF_RE = re.compile(r"""assets/icons/([^\s"'()<>]+)""")
ICON_RE = re.compile(r"""([^/]*(?:icon|logo|favicon|avatar|brand|app)[^/]*)\.(png|svg|ico|webp|jpg|jpeg|gif)$""", re.I)
BAD_RE = re.compile(r"""(node_modules|/tests?/|sample|screenshot|preview|banner|cover|background|readme|license|\.github/|/docs?/img/)""", re.I)
STEM = {"icon": 0, "favicon": 1, "logo": 2, "app": 3, "avatar": 4, "brand": 5}
EXT = {"png": 0, "svg": 1, "webp": 2, "ico": 3, "jpg": 5, "jpeg": 6, "gif": 9}

LOG = []


def log(msg):
    LOG.append(msg)
    print(msg)


def http_get(url, raw=False):
    headers = {"User-Agent": "icon-fixer", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    return data if raw else json.loads(data)


def safe(text):
    return re.sub(r"""[^a-z0-9_.-]""", "-", text.lower())


def frames(path):
    out = subprocess.run(["identify", "-format", "%w %h\n", str(path)],
                         capture_output=True, text=True, timeout=40).stdout
    return [tuple(map(int, line.split())) for line in out.strip().splitlines() if line.strip()]


def largest_frame(path):
    sizes = frames(path)
    if not sizes:
        return 0, (0, 0)
    idx = max(range(len(sizes)), key=lambda i: sizes[i][0] * sizes[i][1])
    return idx, sizes[idx]


def min_side(path):
    if path.suffix.lower() == ".svg":
        return 999
    sizes = frames(path)
    if not sizes:
        return 0
    return max(min(w, h) for w, h in sizes)


def convert(src, dst, size="128x128", quality="92"):
    subprocess.run(["convert", src, "-resize", size, "-background", "none",
                    "-gravity", "center", "-extent", size, "-strip",
                    "-quality", quality, str(dst)], check=True, capture_output=True, timeout=90)


def trim_box(path):
    idx, (w, h) = largest_frame(path)
    out = subprocess.run(["convert", "{}[{}]".format(path, idx), "-fuzz", "8%", "-trim",
                          "+repage", "-format", "%w %h", "info:"],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    try:
        tw, th = map(int, out.split()[:2])
    except ValueError:
        return w, h, w, h
    return w, h, tw, th


def build_repo_map(html):
    mapping = {}
    for key, fname in re.findall(r'''"([a-z0-9_.-]+/[a-z0-9_.-]+)": "assets/icons/([^"]+)"''', html):
        mapping.setdefault(fname, key)
    for url, fname in re.findall(r'''"https://github\.com/([^/"]+/[^/"]+)"[,\]]*\s*"assets/icons/([^"]+)"''', html):
        mapping.setdefault(fname, url.lower())
    for fname, url in re.findall(r'''"assets/icons/([^"]+)"[,\]]*\s*"https://github\.com/([^/"]+/[^/"]+)"''', html):
        mapping.setdefault(fname, url.lower())
    return mapping


def upgrade_low_res(html, repo_map):
    files = sorted(set(REF_RE.findall(html)))
    fixed = 0
    for fname in files:
        src = ICONS / fname
        if not src.exists() or src.suffix.lower() == ".svg" or min_side(src) >= 96:
            continue
        owner_repo = repo_map.get(fname)
        if not owner_repo:
            owner = fname[len("owner__"):].rsplit(".", 1)[0] if fname.startswith("owner__") else None
            if owner:
                try:
                    data = http_get("https://github.com/{}.png?size=460".format(owner), raw=True)
                    tmp = pathlib.Path("/tmp/avatar.png")
                    tmp.write_bytes(data)
                    new = ICONS / (safe("owner__" + owner) + ".webp")
                    convert(tmp, new, "176x176", "88")
                    html = html.replace("assets/icons/" + fname, "assets/icons/" + new.name)
                    log("avatar upgraded: {} -> {}".format(fname, new.name))
                    fixed += 1
                except Exception as exc:
                    log("avatar fail {}: {}".format(fname, type(exc).__name__))
            continue
        owner, repo = owner_repo.split("/", 1)
        try:
            meta = http_get("{}/repos/{}/{}".format(API, owner, repo))
            full = meta["full_name"]
            branch = meta.get("default_branch") or "main"
            tree = http_get("{}/repos/{}/git/trees/{}?recursive=1".format(
                API, owner, repo, urllib.parse.quote(branch)))
            paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
            cands = [p for p in paths if ICON_RE.search(p) and not BAD_RE.search(p)]
            cands.sort(key=lambda p: (STEM.get(re.sub(r"""[^a-z]""", "", pathlib.Path(p).stem.lower()), 9),
                                      EXT.get(pathlib.Path(p).suffix.lower().lstrip("."), 9),
                                      p.count("/"), len(p)))
            best = None
            for path in cands[:10]:
                ext = pathlib.Path(path).suffix.lower().lstrip(".")
                url = "https://raw.githubusercontent.com/{}/{}/{}".format(
                    full, urllib.parse.quote(branch), urllib.parse.quote(path, safe="/~"))
                tmp = pathlib.Path("/tmp/cand." + ext)
                try:
                    tmp.write_bytes(http_get(url, raw=True))
                except Exception:
                    continue
                side = 999 if ext == "svg" else min_side(tmp)
                if best is None or side > best[0]:
                    best = (side, ext, tmp, path)
                if side >= 512:
                    break
            if not best or best[0] < 96:
                log("no better source: {} ({})".format(fname, owner_repo))
                continue
            side, ext, tmp, path = best
            if ext == "svg":
                new = ICONS / (safe(full.replace("/", "__")) + ".svg")
                new.write_bytes(tmp.read_bytes())
            else:
                new = ICONS / (safe(full.replace("/", "__")) + ".webp")
                idx, _ = largest_frame(tmp)
                convert("{}[{}]".format(tmp, idx), new)
            html = html.replace("assets/icons/" + fname, "assets/icons/" + new.name)
            log("upgraded {} ({}px -> {})".format(fname, side, new.name))
            fixed += 1
        except Exception as exc:
            log("upgrade fail {}: {} {}".format(fname, type(exc).__name__, str(exc)[:60]))
        time.sleep(0.05)
    return html, fixed


def tighten(html):
    files = sorted(set(REF_RE.findall(html)))
    fixed = 0
    for fname in files:
        src = ICONS / fname
        if not src.exists() or src.suffix.lower() == ".svg":
            continue
        w, h, tw, th = trim_box(src)
        if not tw or not th or not w or not h:
            continue
        cover = min(tw, th) / float(min(w, h))
        aspect = min(tw, th) / float(max(tw, th))
        if cover >= 0.75 or aspect < 0.55 or min(tw, th) < 48:
            continue
        idx, _ = largest_frame(src)
        new = src.with_name(src.stem + ".fit.webp")
        try:
            subprocess.run(["convert", "{}[{}]".format(src, idx), "-fuzz", "8%", "-trim", "+repage",
                            "-resize", "124x124", "-background", "none", "-gravity", "center",
                            "-extent", "128x128", "-strip", "-quality", "92", str(new)],
                           check=True, capture_output=True, timeout=90)
        except Exception as exc:
            log("tighten fail {}: {}".format(fname, type(exc).__name__))
            continue
        rel = str(new.relative_to(ICONS))
        html = html.replace("assets/icons/" + fname, "assets/icons/" + rel)
        log("tightened {} (cover {:.2f})".format(fname, cover))
        fixed += 1
    return html, fixed


CSS_OLD = """        .tool-icon {
            width: 31.5px; height: 31.5px; flex: 0 0 31.5px; display: grid;
            position: relative; overflow: hidden; place-items: center;
            margin-right: 12px; border-radius: 10px;
            background: #f5eee2; font-size: 15.75px;
        }
        .tool-icon img {
            position: absolute; inset: 0; width: 100%; height: 100%;
            padding: 3px; object-fit: contain; background: #fff;
        }"""

CSS_NEW = """        .tool-icon {
            width: 32px; height: 32px; flex: 0 0 32px; display: grid;
            position: relative; overflow: hidden; place-items: center;
            margin-right: 12px; border-radius: 10px;
            background: #f5eee2; font-size: 16px;
        }
        .tool-icon img {
            position: absolute; inset: 0; width: 100%; height: 100%;
            padding: 2px; object-fit: contain; background: #fff;
            opacity: 0; transition: opacity 0.2s ease-out;
            backface-visibility: hidden;
        }
        .tool-icon img.is-ready { opacity: 1; }
        @media (prefers-reduced-motion: reduce) {
            .tool-icon img { transition: none; }
        }"""

JS_HEAD_OLD = """    document.querySelectorAll(".tool-card").forEach((card) => {"""
JS_HEAD_NEW = """    document.querySelectorAll(".tool-card").forEach((card, cardIndex) => {"""

JS_EMOJI_OLD = """        toolIcon.setAttribute("aria-hidden", "true");
        toolIcon.textContent = icon;"""
JS_EMOJI_NEW = """        toolIcon.setAttribute("aria-hidden", "true");"""

JS_IMG_OLD = """        const image = document.createElement("img");
        image.alt = "";
        image.loading = "lazy";
        image.decoding = "async";
        let usingFallback = !iconUrl;
        image.onerror = () => {
            if (usingFallback) {
                image.remove();
                return;
            }
            usingFallback = true;
            image.src = fallbackIconUrl;
        };
        image.src = iconUrl || fallbackIconUrl;
        toolIcon.append(image);"""

JS_IMG_NEW = """        const image = document.createElement("img");
        image.alt = "";
        image.loading = cardIndex < 24 ? "eager" : "lazy";
        image.decoding = "async";
        const revealIcon = () => image.classList.add("is-ready");
        if (image.complete && image.naturalWidth > 0) revealIcon();
        image.addEventListener("load", revealIcon);
        let usingFallback = !iconUrl;
        image.onerror = () => {
            image.classList.remove("is-ready");
            if (usingFallback) {
                image.remove();
                toolIcon.textContent = icon;
                return;
            }
            usingFallback = true;
            image.src = fallbackIconUrl;
        };
        image.src = iconUrl || fallbackIconUrl;
        toolIcon.append(image);"""


def patch_html(html):
    for old, new, tag in ((CSS_OLD, CSS_NEW, "css"),
                          (JS_HEAD_OLD, JS_HEAD_NEW, "js-head"),
                          (JS_EMOJI_OLD, JS_EMOJI_NEW, "js-emoji"),
                          (JS_IMG_OLD, JS_IMG_NEW, "js-img")):
        n = html.count(old)
        if n != 1:
            raise SystemExit("patch anchor {} hit {} times".format(tag, n))
        html = html.replace(old, new, 1)
        log("patched " + tag)
    return html


def prune(html):
    refs = set(REF_RE.findall(html))
    removed = 0
    for f in ICONS.rglob("*"):
        if not f.is_file() or f.name.startswith("_") or f.name.startswith("site-icon."):
            continue
        rel = str(f.relative_to(ICONS))
        if rel not in refs:
            f.unlink()
            removed += 1
    log("pruned {} unreferenced files".format(removed))


def main():
    hp = pathlib.Path("index.html")
    html = hp.read_text(encoding="utf-8")
    repo_map = build_repo_map(html)
    log("repo map entries: {}".format(len(repo_map)))
    html, n1 = upgrade_low_res(html, repo_map)
    html, n2 = tighten(html)
    html = patch_html(html)
    prune(html)
    hp.write_text(html, encoding="utf-8")
    log("done: upgraded {}, tightened {}".format(n1, n2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FATAL", type(exc).__name__, exc)
        sys.exit(1)
