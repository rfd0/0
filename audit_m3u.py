from pathlib import Path

bak = Path(r"D:\APKs\Laptop APKs\M3U\11222026,m3u.bak")
cur = Path(r"D:\APKs\Laptop APKs\M3U\11222026,m3u")

def load_map(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    items = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            ext = lines[i]
            grp = ""
            url = ""
            j = i + 1
            while j < len(lines) and not lines[j].startswith("#EXTINF"):
                s = lines[j].strip()
                if s.startswith("#EXTGRP:"):
                    grp = s.split(":", 1)[1].strip()
                elif s and not s.startswith("#"):
                    url = s
                j += 1
            title = ext.split(",")[-1].strip()
            items.append((url, title, grp))
            i = j
        else:
            i += 1
    return items

b_items = load_map(bak)
c_items = load_map(cur)
b_by_url = {u: (t, g) for u, t, g in b_items if u}

title_diffs = 0
for u, t, g in c_items:
    if u in b_by_url and b_by_url[u][0] != t:
        title_diffs += 1
        if title_diffs <= 15:
            print(f"TITLE CHANGED for {u}:\n  BAK: {b_by_url[u][0]} [{b_by_url[u][1]}]\n  CUR: {t} [{g}]")

print("Total URLs where title changed between BAK and CUR:", title_diffs)
