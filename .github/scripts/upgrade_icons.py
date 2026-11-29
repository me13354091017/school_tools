# -*- coding: utf-8 -*-
"""把分辨率 <96px 的图标换成仓库内的更大素材。"""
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
ICON_RE = re.compile(r"""([^/]*(?:icon|logo|favicon|avatar|brand|app)[^/]*)\.(png|svg|ico|webp)$""", re.I)
BAD_RE = re.compile(r"""(node_modules|/tests?/|sample|screenshot|preview|banner|cover|background|readme|license|\.github/)""", re.I)
EXT = {"png": 0, "svg": 1, "webp": 2, "ico": 3}


def log(msg):
    print(msg)


def http_get(url, raw=False):
    headers = {"User-Agent": "icon-upgrader", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    return data if raw else json.loads(data)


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
    sizes = frames(path)
    return max(min(w, h) for w, h in sizes) if sizes else 0


def build_repo_map(html):
    mapping = {}
    for key, fname in re.findall(r'''"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)": "assets/icons/([^"]+)"''', html):
        mapping.setdefault(fname, key)
    return mapping


def try_repo(owner, repo, need=96):
    try:
        meta = http_get("{}/repos/{}/{}".format(API, owner, repo))
    except Exception as exc:
        log("  repo fail {}/{} {}".format(owner, repo, type(exc).__name__))
        return None
    full = meta["full_name"]
    branch = meta.get("default_branch") or "main"
    try:
        tree = http_get("{}/repos/{}/git/trees/{}?recursive=1".format(
            API, owner, repo, urllib.parse.quote(branch)))
    except Exception as exc:
        log("  tree fail {}/{} {}".format(owner, repo, type(exc).__name__))
        return None
    paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
    cands = [p for p in paths if ICON_RE.search(p) and not BAD_RE.search(p)]
    cands.sort(key=lambda p: (EXT.get(pathlib.Path(p).suffix.lower().lstrip("."), 9), p.count("/"), len(p)))
    log("  {}/{} blobs {} cands {}".format(full, branch, len(paths), len(cands)))
    best = None
    for path in cands[:8]:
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
    if best and best[0] >= need:
        log("  best {} {}px".format(best[3], best[0]))
        return best
    return None


def main():
    hp = pathlib.Path("index.html")
    html = hp.read_text(encoding="utf-8")
    refs = sorted(set(REF_RE.findall(html)))
    repo_map = build_repo_map(html)
    targets = []
    for f in refs:
        p = ICONS / f
        if not p.exists() or p.suffix.lower() == ".svg":
            continue
        side = min_side(p)
        if side < 96:
            targets.append((f, side))
    log("targets {}: {}".format(len(targets), ", ".join("{}={}px".format(a, b) for a, b in targets)))
    log("repo map {}".format(len(repo_map)))
    done = 0
    for fname, side in targets:
        stem = fname.rsplit(".", 1)[0]
        made = False
        if stem.startswith("owner__"):
            login = stem[len("owner__"):]
            try:
                data = http_get("https://github.com/{}.png?size=460".format(login), raw=True)
                tmp = pathlib.Path("/tmp/avatar.png")
                tmp.write_bytes(data)
                new = ICONS / (stem + ".webp")
                subprocess.run(["convert", str(tmp), "-resize", "176x176", "-background", "none",
                                "-gravity", "center", "-extent", "176x176", "-strip", "-quality", "88",
                                str(new)], check=True, capture_output=True, timeout=60)
                html = html.replace("assets/icons/" + fname, "assets/icons/" + new.name)
                log("avatar {} -> {}".format(fname, new.name))
                done += 1
                made = True
            except Exception as exc:
                log("avatar fail {} {}".format(fname, type(exc).__name__))
        if made:
            continue
        cands = []
        key = repo_map.get(fname)
        if key:
            cands.append(tuple(key.split("/", 1)))
        if stem.find("__") > 0:
            o, r = stem.split("__", 1)
            if (o, r) not in cands:
                cands.append((o, r))
        hit = None
        for owner, repo in cands[:4]:
            hit = try_repo(owner, repo, 96)
            if hit:
                break
        if not hit:
            log("keep {} {}px | {}".format(fname, side, " ".join(c[0] + "/" + c[1] for c in cands[:4])))
            continue
        size, ext, tmp, path = hit
        if ext == "svg":
            new = ICONS / (stem + ".svg")
            new.write_bytes(tmp.read_bytes())
        else:
            idx, _ = largest_frame(tmp)
            new = ICONS / (stem + ".webp")
            subprocess.run(["convert", "{}[{}]".format(tmp, idx), "-resize", "128x128", "-background", "none",
                            "-gravity", "center", "-extent", "128x128", "-strip", "-quality", "92",
                            str(new)], check=True, capture_output=True, timeout=90)
        html = html.replace("assets/icons/" + fname, "assets/icons/" + new.name)
        log("upgraded {} {}px -> {} ({})".format(fname, size, new.name, path))
        done += 1
        time.sleep(0.05)

    hp.write_text(html, encoding="utf-8")
    refs2 = set(REF_RE.findall(html))
    removed = 0
    for f in ICONS.rglob("*"):
        if not f.is_file() or f.name.startswith("_") or f.name.startswith("site-icon."):
            continue
        if str(f.relative_to(ICONS)) not in refs2:
            f.unlink()
            removed += 1
    log("done: upgraded {}, pruned {}".format(done, removed))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FATAL", type(exc).__name__, exc)
        sys.exit(1)
