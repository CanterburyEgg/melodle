"""Step 4: fetch 30s preview URLs for every kept song (Spotify embed page).
Writes .cache/disney/previews.json; re-run build.py afterwards to merge them in."""
import importlib.util, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("df", HERE / "common.py")
df = importlib.util.module_from_spec(spec); spec.loader.exec_module(df)
d = json.load(open(df.REPO / "disney" / "songbook.json"))
out_path = df.CACHE / "previews.json"
out = json.load(open(out_path)) if out_path.exists() else {}
for m in d["movies"]:
    for s in m["songs"]:
        if (s["cut"] and not s.get("songMode")) or out.get(s["id"]):
            continue
        emb = df.fetch_embed(s["id"])
        out[s["id"]] = emb.get("preview", "")
        print(("OK  " if out[s["id"]] else "NONE"), m["title"][:24], "|", s["title"], flush=True)
        out_path.write_text(json.dumps(out, indent=1))
print("missing:", sum(1 for v in out.values() if not v), "of", len(out))
