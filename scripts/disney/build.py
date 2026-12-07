"""Step 3: build disney/songbook.json + playlists/disney.txt from .cache/disney/raw3.json.

Cutoff (per movie): keep a song if its Spotify popularity (max across all versions
by the original performers) is >= (average of the movie's top-3 songs) - 10, and >= 40.
"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CACHE = REPO / ".cache" / "disney"
raw = json.load(open(CACHE / "raw3.json"))
D, FLOOR, TOPK = 10, 40, 3

# Instrumentals (no lyrics) are dropped entirely
DROP = {("robinhood", "Whistle-Stop")}
# Manual adds where the original recording isn't on Spotify
ADD = {
    ("pooh", "The Wonderful Thing About Tiggers"): {
        "id": "26pgDPmuZy1dmC14jxAdA0", "name": "The Wonderful Thing About Tiggers - From \"Winnie The Pooh\"",
        "pop": 48, "artists": "Tigger, Jim Cummings", "album": "Disney's Greatest Vol. 3", "album_date": "2002",
        "picture": "https://i.scdn.co/image/ab67616d00001e02ea64ccdfa35a32dddeaec8fc", "soundtrack": False, "popish": False},
}
for (mid, title), m in ADD.items():
    for s in raw[mid]["songs"]:
        if s["title"] == title and not s.get("matches"):
            s["matches"] = [m]; s["pop"] = m["pop"]
for mid, title in DROP:
    raw[mid]["songs"] = [s for s in raw[mid]["songs"] if s["title"] != title]


def is_medley(m, title):
    base = re.split(r"\s+-\s+", m["name"])[0]
    return "/" in base and "/" not in title


def pick_rep(s):
    ms = s["matches"]
    return sorted(ms, key=lambda m: (is_medley(m, s["title"]), m["popish"], not m["soundtrack"], -m["pop"]))[0]


def big(url):
    # Spotify 300px -> 640px album art
    return url.replace("ab67616d00001e02", "ab67616d0000b273")


COVER_OVERRIDE = {
    "pooh": "https://i.scdn.co/image/ab67616d0000b273154410c53aa395b828551a24",       # Many Adventures of Winnie the Pooh (Disney)
    "robinhood": "https://i.scdn.co/image/ab67616d0000b273a806957a9fde27fbcdea70f4",  # Legacy Collection: Robin Hood
}
FOREIGN = re.compile(r"dansk|thai|maori|māori|georgian|cantonese|vaiana|król|krol|hopukanga|japan|saundtrek|originalnyi|mulan ii|moana 2|frozen 2|jack 2 pack|tiana and", re.I)


def pick_cover(mid, m):
    if mid in COVER_OVERRIDE:
        return COVER_OVERRIDE[mid]
    rx = next(x for x in MOVIES_RX if x[0] == mid)[1]
    if mid in ("moana2", "frozen2"):
        foreign = re.compile(r"dansk|thai|maori|māori|georgian|cantonese|vaiana|król|krol|japan|saundtrek|originalnyi", re.I)
    else:
        foreign = FOREIGN
    tally = {}
    for s in m["songs"]:
        for x in s.get("matches", []):
            an = x["album"]
            if not x.get("picture") or foreign.search(an) or "legacy" in an.lower():
                continue
            if not re.search(rx, re.sub(r"[^a-z0-9 ]+", " ", an.lower()).strip()):
                continue
            k = tally.setdefault(an, [0, x["picture"]])
            k[0] += 1
    best = sorted(tally.items(), key=lambda kv: (-kv[1][0], "original" not in kv[0].lower(), len(kv[0])))
    return big(best[0][1][1]) if best else ""


import importlib.util
_spec = importlib.util.spec_from_file_location("df", HERE / "common.py")
_df = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_df)
MOVIES_RX = [(mv[0], mv[4]) for mv in _df.MOVIES]

movies = []
_pv_path = CACHE / "previews.json"
PREVIEWS = json.load(open(_pv_path)) if _pv_path.exists() else {}
playlist, check = [], []
total_keep = 0
for mid, m in sorted(raw.items(), key=lambda kv: kv[1]["year"]):
    songs = [s for s in m["songs"] if s.get("matches")]
    songs.sort(key=lambda s: -s["pop"])
    top = songs[:TOPK]
    ref = sum(s["pop"] for s in top) / len(top)
    bar = max(ref - D, FLOOR)
    out = []
    for s in songs:
        rep = pick_rep(s)
        keep = s["pop"] >= bar
        out.append({
            "id": rep["id"], "title": s["title"], "pop": s["pop"], "artists": rep["artists"],
            "picture": rep["picture"], "uri": f"spotify:track:{rep['id']}", "preview": PREVIEWS.get(rep["id"], ""), "cut": not keep,
        })
        if keep:
            total_keep += 1
            playlist.append(f"https://open.spotify.com/track/{rep['id']}")
            check.append(f"{m['title']:34} | {s['pop']:3d} | {s['title'][:40]:40} -> {rep['name'][:50]} | {rep['artists'][:40]} | {rep['album'][:40]}")
    missing = [s["title"] for s in m["songs"] if not s.get("matches")]
    movies.append({"id": mid, "title": m["title"], "year": m["year"], "cover": pick_cover(mid, m), "bar": round(bar, 1), "songs": out, "unavailable": missing})
    print(f"{m['title'][:30]:30} bar {bar:5.1f}  keep {sum(not x['cut'] for x in out)}  cut {sum(x['cut'] for x in out)}" + (f"  (not on Spotify: {', '.join(missing)})" if missing else ""))

(REPO / "disney").mkdir(exist_ok=True)
(REPO / "disney" / "songbook.json").write_text(json.dumps({"rule": f"keep if pop >= avg(top {TOPK}) - {D} and >= {FLOOR}", "movies": movies}, indent=1, ensure_ascii=False))
(REPO / "playlists").mkdir(exist_ok=True)
(REPO / "playlists" / "disney.txt").write_text("\n".join(playlist) + "\n")
(REPO / "playlists" / "disney_check.txt").write_text("\n".join(check) + "\n")
print("kept", total_keep, "songs across", len(movies), "movies")
