import json
import pathlib
import re
import subprocess
import sys
import urllib.request

ICONS = pathlib.Path("assets/icons")
REF_RE = re.compile(r"""assets/icons/([^\s"'()<>]+)""")


def download(url, dst):
    req = urllib.request.Request(url, headers={"User-Agent": "icon-refresh"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        dst.write_bytes(resp.read())


def main():
    manifest = json.loads(pathlib.Path(".github/icons_manifest.json").read_text(encoding="utf-8"))
    html = pathlib.Path("index.html").read_text(encoding="utf-8")
    done = 0
    for item in manifest:
        url = item["url"]
        ext = url.rsplit(".", 1)[-1].lower()
        tmp = pathlib.Path("/tmp/src." + ext)
        try:
            download(url, tmp)
        except Exception as exc:
            print("download fail {} {}".format(url, type(exc).__name__))
            continue
        target = ICONS / item["new"]
        if ext == "svg":
            target.write_bytes(tmp.read_bytes())
        else:
            if ext == "ico":
                sizes = [tuple(map(int, l.split())) for l in subprocess.run(
                    ["identify", "-format", "%w %h\n", str(tmp)], capture_output=True, text=True).stdout.strip().splitlines() if l.strip()]
                if not sizes:
                    print("no frames {}".format(url))
                    continue
                idx = max(range(len(sizes)), key=lambda i: sizes[i][0] * sizes[i][1])
                src = "{}[{}]".format(tmp, idx)
                print("frame {} {}x{}".format(url, sizes[idx][0], sizes[idx][1]))
            else:
                src = str(tmp)
            subprocess.run(["convert", src, "-resize", "128x128", "-background", "none", "-gravity", "center",
                            "-extent", "128x128", "-strip", "-quality", "92", str(target)],
                           check=True, capture_output=True, timeout=90)
        html = html.replace("assets/icons/" + item["old"], "assets/icons/" + item["new"])
        print("replaced {} -> {}".format(item["old"], item["new"]))
        done += 1

    pathlib.Path("index.html").write_text(html, encoding="utf-8")
    refs = set(REF_RE.findall(html))
    removed = 0
    for f in ICONS.rglob("*"):
        if not f.is_file() or f.name.startswith("_") or f.name.startswith("site-icon."):
            continue
        if str(f.relative_to(ICONS)) not in refs:
            f.unlink()
            removed += 1
    print("done: replaced {}, pruned {}".format(done, removed))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FATAL", type(exc).__name__, exc)
        sys.exit(1)
