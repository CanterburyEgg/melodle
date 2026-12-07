"""Second pass: for songs that are missing or whose best version is a medley track
("Intro / Song"), search harder (title + original performer) for a clean standalone
recording, merge matches. Step 2. Writes .cache/disney/raw3.json."""
import importlib.util, json, re, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
f2 = load("fetch")
df = f2.df

f2.ALLOW["cinderella"] += r"|Cinderella Chorus"
MOVIES = {m[0]: m for m in df.MOVIES}
data = json.load(open(df.CACHE / "raw2.json"))


def candidates(mid, title, targets, allow_words, queries):
    mv = MOVIES[mid]; rx, windows = mv[4], mv[6]
    allow = re.compile(f2.ALLOW[mid], re.I)
    seen = {}
    for q in queries:
        for off in (0, 10):
            res = df.sp_get("https://api.spotify.com/v1/search?" + urllib.parse.urlencode({"q": q, "type": "track", "limit": 10, "offset": off}))
            items = ((res or {}).get("tracks") or {}).get("items") or []
            for t in items:
                if t and t["id"] not in seen:
                    seen[t["id"]] = t
            if len(items) < 10:
                break
    out = []
    for t in seen.values():
        name = t["name"]; lname = df.strip_accents(name).lower()
        if not (f2.segs_of(name) & targets):
            continue
        bad = df.GLOBAL_TRACK_BAD.search(lname)
        if bad and not any(w in lname for w in allow_words) and not (bad.group(0) == "reprise" and "reprise" in title.lower()):
            continue
        artists = ", ".join(a["name"] for a in t["artists"])
        if not allow.search(artists) or df.BAD_ARTISTS.search(artists):
            continue
        alb = t["album"]; an = df.norm_album(alb.get("name", ""))
        if f2.ALBUM_BAD.search(an):
            continue
        ry = int((alb.get("release_date") or "0")[:4] or 0)
        if any(a <= ry <= b for a, b in windows):
            continue
        imgs = alb.get("images") or []
        pic = next((i["url"] for i in imgs if i.get("width") == 300), imgs[0]["url"] if imgs else "")
        out.append({"id": t["id"], "name": name, "pop": t["popularity"], "artists": artists, "album": alb["name"],
                    "album_date": alb.get("release_date", ""), "picture": pic, "soundtrack": bool(re.search(rx, an)),
                    "popish": bool(df.POPISH.search(lname))})
    return out


for mv in df.MOVIES:
    mid = mv[0]
    for spec, s in zip(mv[7], data[mid]["songs"]):
        title, aliases, allow_words = spec if isinstance(spec, tuple) else (spec, [], [])
        aliases = list(aliases) + f2.EXTRA_ALIASES.get((mid, title), [])
        targets = {df.norm_title(title)} | set(aliases)
        rep = s.get("rep")
        medley = bool(rep and "/" in re.split(r"\s+-\s+", rep["name"])[0])
        if rep and not medley:
            continue
        qs = []
        if rep:
            qs.append(f'{title} {rep["artists"].split(",")[0]}')
        qs.append(f'"{title}" {mv[1]}')
        if mid == "cinderella" and title == "Cinderella":
            qs.append("Cinderella Chorus Main Title")
        new = candidates(mid, title, targets, allow_words, qs)
        ids = {m["id"] for m in s["matches"]}
        merged = s["matches"] + [m for m in new if m["id"] not in ids]
        merged.sort(key=lambda m: -m["pop"])
        s["matches"] = merged[:10]
        if merged:
            s["pop"] = merged[0]["pop"]
        print(f"[{mid}] {title}: {'medley' if medley else 'missing'} -> " + (", ".join(f"{m['pop']} {m['name'][:40]} ({m['album'][:25]})" for m in merged[:3]) or "NONE"), flush=True)

(df.CACHE / "raw3.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
print("DONE")
