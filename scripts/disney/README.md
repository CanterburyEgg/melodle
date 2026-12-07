# Disney Songbook pipeline

Builds the data for the unlinked page at `/disney/` (`disney/index.html`).

Run from the repo root (Spotify steps need network + `spotify-creds.json`):

1. `python3 scripts/disney/fetch.py` — search Spotify for every candidate song (original performers only).
2. `python3 scripts/disney/fix.py` — find clean standalone versions of songs that only came back as medleys.
3. `python3 scripts/disney/build.py` — apply the cutoff and write `disney/songbook.json` + `playlists/disney.txt`.
4. `python3 scripts/disney/previews.py` — fetch 30s clip URLs, then re-run `build.py` to merge them.

**Cutoff:** a song is kept if its Spotify popularity (max across versions by the original performers)
is at least the average of its movie's top 3 songs minus 10, and at least 40.

**Edit points:**
- Movies and candidate songs: `MOVIES` in `common.py`.
- Original-performer allowlists: `ALLOW` in `fetch.py`.
- Manual adds/drops (e.g. Tiggers, Whistle-Stop) and cover overrides: top of `build.py`.

Intermediate files live in `.cache/disney/` (gitignored).
