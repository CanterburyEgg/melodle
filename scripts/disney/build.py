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
ADD[("sleepingbeauty", "Once Upon a Dream")] = {
    "id": "2urMIG2y7CsnH206CxykV0", "name": "Once Upon a Dream - From \"Sleeping Beauty\" / Soundtrack Version",
    "pop": 55, "artists": "Mary Costa, Bill Shirley, Chorus - Sleeping Beauty", "album": "Disney's Greatest Volume 1", "album_date": "2001",
    "picture": "https://i.scdn.co/image/ab67616d00001e029a1b229fe1a132abf9599362", "soundtrack": False, "popish": False}
COVER_SONG_ONLY = {"sleepingbeauty": "https://i.scdn.co/image/ab67616d0000b2739a1b229fe1a132abf9599362"}

# Songs that miss the per-soundtrack cutoff but are too iconic to leave out of the SONGS-only bracket
SONG_MODE_EXTRA = {
    ("frozen", "In Summer"), ("tarzan", "Trashin' the Camp"), ("hercules", "A Star Is Born"),
    ("nightmare", "Making Christmas"), ("pocahontas", "Savages"), ("pocahontas", "Mine, Mine, Mine"),
    ("mermaid", "Les Poissons"), ("poppins", "Let's Go Fly a Kite"),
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


# Force a specific recording where the most-streamed one isn't the version people picture.
# Old ids are kept in "was" so saved progress in the browser carries over.
REP_OVERRIDE = {
    ("coco", "Remember Me"): ("4ljlAxfaEjO4Q4g9FMtVj4", ["2cFGv8v5DcbJXHEdzouFne"]),   # Ernesto de la Cruz, not the Lullaby
}


def pick_rep(s, mid=None):
    ov = REP_OVERRIDE.get((mid, s["title"]))
    if ov:
        hit = next((m for m in s["matches"] if m["id"] == ov[0]), None)
        if hit:
            return hit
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
SONGS_ONLY = getattr(_df, "SONGS_ONLY", set())
extra_lines = []
for mid, m in sorted(raw.items(), key=lambda kv: kv[1]["year"]):
    songs_only = mid in SONGS_ONLY
    songs = [s for s in m["songs"] if s.get("matches")]
    if not songs:
        continue
    songs.sort(key=lambda s: -s["pop"])
    top = songs[:TOPK]
    ref = sum(s["pop"] for s in top) / len(top)
    bar = max(ref - D, FLOOR)
    out = []
    for s in songs:
        rep = pick_rep(s, mid)
        ov = REP_OVERRIDE.get((mid, s["title"]))
        keep = s["pop"] >= bar and not songs_only
        song_mode = songs_only or (mid, s["title"]) in SONG_MODE_EXTRA
        out.append({
            "id": rep["id"], "title": s["title"], "pop": s["pop"], "artists": rep["artists"],
            "picture": rep["picture"], "uri": f"spotify:track:{rep['id']}", "preview": PREVIEWS.get(rep["id"], ""), "cut": not keep,
            **({"songMode": True} if song_mode and not keep else {}),
            **({"was": ov[1]} if ov and rep["id"] == ov[0] else {}),
        })
        if song_mode and not keep:
            extra_lines.append((f"https://open.spotify.com/track/{rep['id']}", f"{m['title']:34} | {s['pop']:3d} | {s['title'][:40]:40} -> {rep['name'][:50]} | {rep['artists'][:40]} | {rep['album'][:40]}  [songs-only]"))
        if keep:
            total_keep += 1
            playlist.append(f"https://open.spotify.com/track/{rep['id']}")
            check.append(f"{m['title']:34} | {s['pop']:3d} | {s['title'][:40]:40} -> {rep['name'][:50]} | {rep['artists'][:40]} | {rep['album'][:40]}")
    missing = [s["title"] for s in m["songs"] if not s.get("matches")]
    cover = COVER_SONG_ONLY.get(mid) or pick_cover(mid, m)
    movies.append({"id": mid, "title": m["title"], "year": m["year"], "cover": cover, "bar": round(bar, 1), "songs": out, "unavailable": missing,
                   **({"songsOnly": True} if songs_only else {})})
    print(f"{m['title'][:30]:30} bar {bar:5.1f}  keep {sum(not x['cut'] for x in out)}  cut {sum(x['cut'] for x in out)}" + (f"  (not on Spotify: {', '.join(missing)})" if missing else ""))

(REPO / "disney").mkdir(exist_ok=True)
(REPO / "disney" / "songbook.json").write_text(json.dumps({"rule": f"keep if pop >= avg(top {TOPK}) - {D} and >= {FLOOR}", "movies": movies}, indent=1, ensure_ascii=False))
playlist += [u for u, _ in extra_lines]
check += [c for _, c in extra_lines]
(REPO / "playlists").mkdir(exist_ok=True)
(REPO / "playlists" / "disney.txt").write_text("\n".join(playlist) + "\n")
(REPO / "playlists" / "disney_check.txt").write_text("\n".join(check) + "\n")
print("kept", total_keep, "soundtrack songs across", sum(1 for m in movies if not m.get("songsOnly")), "movies, plus", len(extra_lines), "songs-only extras")
