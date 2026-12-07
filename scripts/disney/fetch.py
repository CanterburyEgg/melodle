"""Step 1: search Spotify for every candidate song, keeping only recordings by the
ORIGINAL film performers (kills knockoffs/lullaby covers, catches Legacy Collection /
compilation / single versions). Takes each song's max popularity across versions.
Writes .cache/disney/raw2.json. Pass movie ids as args to refetch just those."""
import importlib.util, json, re, sys, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("df", HERE / "common.py")
df = importlib.util.module_from_spec(spec); spec.loader.exec_module(df)
OUT = df.CACHE / "raw2.json"

ALLOW = {
 "snowwhite": r"Adriana Caselotti|Harry Stockwell|Dwarf Chorus|Roy Atwell|Pinto Colvig|Moroni Olsen",
 "pinocchio": r"Cliff Edwards|Dickie Jones|Walter Catlett|Christian Rub|Leigh Harline|Disney Studio Chorus",
 "cinderella": r"Ilene Woods|Verna Felton|Rhoda Williams|Mike Douglas|Mice Chorus|Jud Conlon|James MacDonald|Marion Darlington|Stephanie Stearns",
 "alice": r"Kathryn Beaumont|Jud Conlon|Bill Thompson|Pat O'Malley|Mellomen|Ed ?Wynn|Edwynn|Jerry Colonna|Richard Haydn|Sterling Holloway",
 "lady": r"Peggy Lee|George Givot|Bill Thompson|Oliver Wallace|Sonny Burke",
 "poppins": r"Julie Andrews|Dick Van Dyke|David Tomlinson|Glynis Johns|Ed ?Wynn|Edwynn|Karen Dotrice|Matthew Garber|Elsa Lanchester|Pearl(y|ie)",
 "junglebook": r"Phil Harris|Louis Prima|Bruce Reitherman|Sterling Holloway|Pat O'Malley|Chad Stuart|Darleen Carr|George Sanders|Tim Hudson|Digby Wolfe",
 "robinhood": r"Roger Miller|Phil Harris|Andy Devine|Nancy Adams|Peter Ustinov|Pat Buttram|Brian Bedford|Monica Evans",
 "pooh": r"Sterling Holloway|Paul Winchell|Junius Matthews|John Fiedler|Hal Smith|Sebastian Cabot|Clint Howard|Bruce Reitherman|Jon Walmsley|Disney Studio Chorus|Sherman",
 "mermaid": r"Jodi Benson|Samuel E\.? Wright|Pat Carroll|Ren[eé] Auberjonois|Ship's Chorus|Daughters of Triton|Howard Ashman|Kenneth Mars|Buddy Hackett|Chorus - The Little Mermaid",
 "batb": r"Paige O'Hara|Richard White|Angela Lansbury|Jerry Orbach|Robby Benson|Jesse Corti|David Ogden Stiers|Chorus - Beauty|C[eé]line Dion|Peabo Bryson",
 "aladdin": r"Robin Williams|Brad Kane|Lea Salonga|Bruce Adler|Jonathan Freeman|Scott Weinger|Linda Larkin|Peabo Bryson|Regina Belle",
 "lionking": r"Carmen Twillie|Lebo M|Jason Weaver|Rowan Atkinson|Laura Williams|Jeremy Irons|Whoopi Goldberg|Cheech Marin|Jim Cummings|Nathan Lane|Ernie Sabella|Joseph Williams|Sally Dworsky|Kristle Edwards|Elton John",
 "pocahontas": r"Judy Kuhn|Mel Gibson|David Ogden Stiers|Linda Hunt|Bobbi Page|Jim Cummings|Chorus - Pocahontas|Jon Secada|Shanice|Vanessa Williams",
 "hunchback": r"Tom Hulce|Tony Jay|Paul Kandel|Heidi Mollenhauer|Jason Alexander|Charles Kimbrough|Mary Wickes|David Ogden Stiers|Chorus - The Hunchback",
 "hercules": r"Roger Bart|Danny DeVito|Susan Egan|Lillias White|Cheryl Freeman|LaChanze|Roz Ryan|Vaneese Thomas|Tate Donovan|Chorus - Hercules|Michael Bolton",
 "mulan": r"Lea Salonga|Donny Osmond|Beth Fowler|Marni Nixon|Harvey Fierstein|Jerry Tondo|James Hong|Chorus - Mulan|98|Stevie Wonder|Christina Aguilera",
 "tarzan": r"Phil Collins|Rosie O'Donnell|Glenn Close",
 "brotherbear": r"Phil Collins|Tina Turner|Bulgarian Women's Choir|Blind Boys of Alabama",
 "goofy": r"Aaron Lohr|Tevin Campbell|Bill Farmer|Rosie Gaines|Jason Marsden|Chorus - After Today|Chorus - Lester",
 "nightmare": r"Danny Elfman|Catherine O'Hara|Ken Page|Ed Ivory|Paul Reubens|Glenn Shadix|Citizens of Halloween|Cast - The Nightmare|Kerry Katz|William Hickey|Greg Proops|Randy Crenshaw",
 "ptf": r"Anika Noni Rose|Keith David|Michael-Leon Wooley|Bruno Campos|Jim Cummings|Jenifer Lewis|Terence Blanchard|Terrance Simien|Pinnacle Gospel|Dr\. John|Ne-Yo",
 "tangled": r"Mandy Moore|Zachary Levi|Donna Murphy|Brad Garrett|Jeffrey Tambor|Grace Potter",
 "frozen": r"Kristen Bell|Idina Menzel|Santino Fontana|Jonathan Groff|Josh Gad|Maia Wilson|Cast - Frozen|Agatha Lee Monn|Katie Lopez|Livvy Stubenrauch|Demi Lovato",
 "moana": r"Auli'i Cravalho|Dwayne Johnson|Rachel House|Christopher Jackson|Jemaine Clement|Opetaia Foa|Olivia Foa|Lin-Manuel Miranda|Vai Mahina|Te Vaka|Alessia Cara|Louise Bush|Sulata|Nicole Scherzinger",
 "coco": r"Anthony Gonzalez|Gael Garc|Benjamin Bratt|Antonio Sol|Alanna Ubach|Natalia Lafourcade|Miguel|Ana Ofelia",
 "frozen2": r"Kristen Bell|Idina Menzel|Josh Gad|Jonathan Groff|Evan Rachel Wood|AURORA|Weezer|Kacey Musgraves",
 "encanto": r"Stephanie Beatriz|Olga Merediz|Jessica Darrow|Carolina Gait|Mauro Castillo|Adassa|Rhenzy Feliz|Diane Guerrero|John Leguizamo|Sebasti[aá]n Yatra|Carlos Vives|Encanto - Cast|Encanto Cast|Wilmer Valderrama",
 "wish": r"Ariana DeBose|Chris Pine|Wish - Cast|Angelique Cabral|Victor Garber|Natasha Rothwell|Jennifer Kumiyama|Harvey Guill|Evan Peters|Ramy Youssef|Niko Vargas|Della Saba|Jon Rudnitsky",
 "moana2": r"Auli'i Cravalho|Dwayne Johnson|Awhimai Fraser|Olivia Foa|Opetaia Foa|Te Vaka|Hual[aā]lai|Rose Matafeo|David Fane|Rachel House|Khaleesi Lambert|Villagers",
 "mufasa": r"Aaron Pierre|Kelvin Harrison|Tiffany Boone|Mads Mikkelsen|Folake|Braelyn Rankins|Theo Somolu|Anika Noni Rose|Keith David|Lebo M|Thandiwe|Preston Nyman|Joanna Jones|Blue Ivy|Seth Rogen|Billy Eichner|John Kani",
 "enchanted": r"Amy Adams|James Marsden|Jon McLaughlin|Carrie Underwood",
 "dalmatians": r"Bill Lee|Cruella",
 "peterpan": r"Jud Conlon|Bobby Driscoll|Kathryn Beaumont|Paul Collins|Tommy Luske|Peter Pan Chorus|Disney Studio Chorus",
 "aristocats": r"Scatman Crothers|Phil Harris|Thurl Ravenscroft|Liz English|Robie Lester",
 "dumbo": r"Betty Noyes|Disney Studio Chorus",
 "sleepingbeauty": r"Mary Costa|Bill Shirley|Chorus - Sleeping Beauty|Sleeping Beauty Chorus",
}

EXTRA_ALIASES = {
 ("hercules", "The Gospel Truth"): ["the gospel truth i", "the gospel truth"],
 ("cinderella", "Sing Sweet Nightingale"): ["oh sing sweet nightingale"],
 ("alice", "How Do You Do and Shake Hands"): ["how dye do and shake hands"],
}

ALBUM_BAD = re.compile(
    r"karaoke|sing ?-?along|singalong|lullab|piano|instrumental|read ?-?along|music box|jazz|lo ?-?fi|"
    r"tribute|a ?cappella|acapella|broadway|stage|musical|london cast|cast recording|in concert|hollywood bowl|"
    r"reimagin|orchestral|symphon|japanese|deutsch|espanol|latino|castellano|francais|italiano|portugues|"
    r"banda sonora|bande originale|colonna sonora|trilha sonora|film-soundtrack|chinese|mandarin|korean|"
    r"relax|sleep|workout|remix|ukulele|guitar|8-bit|chill|songs and story|storybook|story and songs|halloween")


def segs_of(name):
    base = re.split(r"\s+-\s+", name)[0]
    out = {df.norm_title(name)}
    out |= {df.norm_title(p) for p in re.split(r"\s*/\s*", base)}
    for p in re.findall(r"\(([^)]*)\)", base):
        out.add(df.norm_title(p))
    return out


def main():
    only = set(sys.argv[1:])
    data = json.load(open(OUT)) if OUT.exists() else {}
    for movie in df.MOVIES:
        mid, mtitle, year, aq, rx, ex, windows, songs = movie
        if only and mid not in only:
            continue
        if not only and mid in data:
            continue
        allow = re.compile(ALLOW[mid], re.I)
        out_songs = []
        for s in songs:
            title, aliases, allow_words = s if isinstance(s, tuple) else (s, [], [])
            aliases = list(aliases) + EXTRA_ALIASES.get((mid, title), [])
            targets = {df.norm_title(title)} | set(aliases)
            seen = {}
            for q, pages in ((f'track:"{title}" album:"{aq}"', 2), (f'{title} {aq}', 1), (f'track:"{title}"', 2)):
                for off in range(0, 10 * pages, 10):
                    res = df.sp_get("https://api.spotify.com/v1/search?" + urllib.parse.urlencode({"q": q, "type": "track", "limit": 10, "offset": off}))
                    items = ((res or {}).get("tracks") or {}).get("items") or []
                    for t in items:
                        if t and t["id"] not in seen:
                            seen[t["id"]] = t
                    if len(items) < 10:
                        break
            matches = []
            for t in seen.values():
                name = t["name"]
                lname = df.strip_accents(name).lower()
                if not (segs_of(name) & targets):
                    continue
                bad = df.GLOBAL_TRACK_BAD.search(lname)
                if bad and not any(w in lname for w in allow_words):
                    if not (bad.group(0) == "reprise" and "reprise" in title.lower()):
                        continue
                artists = ", ".join(a["name"] for a in t["artists"])
                if not allow.search(artists) or df.BAD_ARTISTS.search(artists):
                    continue
                alb = t["album"]
                an = df.norm_album(alb.get("name", ""))
                if ALBUM_BAD.search(an):
                    continue
                ry = int((alb.get("release_date") or "0")[:4] or 0)
                if any(a <= ry <= b for a, b in windows):
                    continue
                imgs = alb.get("images") or []
                pic = next((i["url"] for i in imgs if i.get("width") == 300), imgs[0]["url"] if imgs else "")
                matches.append({
                    "id": t["id"], "name": name, "pop": t["popularity"], "artists": artists,
                    "album": alb["name"], "album_date": alb.get("release_date", ""), "picture": pic,
                    "soundtrack": bool(re.search(rx, an)),
                    "popish": bool(df.POPISH.search(lname)),
                })
            matches.sort(key=lambda m: -m["pop"])
            if not matches:
                print(f"  [{mid}] MISSING: {title}", flush=True)
                out_songs.append({"title": title, "pop": None, "matches": []})
                continue
            pref = [m for m in matches if m["soundtrack"] and not m["popish"]] or [m for m in matches if not m["popish"]] or matches
            rep = pref[0]
            out_songs.append({"title": title, "pop": matches[0]["pop"], "rep": rep, "matches": matches[:6]})
            print(f"  [{mid}] {matches[0]['pop']:3d}  {title[:30]:30} <- {rep['name'][:34]:34} | {rep['artists'][:24]:24} | {rep['album'][:30]} ({rep['album_date'][:4]})", flush=True)
        data[mid] = {"title": mtitle, "year": year, "songs": out_songs}
        OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        print(f"done {mid}", flush=True)
    print("ALL DONE")


if __name__ == "__main__":
    main()
