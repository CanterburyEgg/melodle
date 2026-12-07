"""Shared pieces for the Disney Songbook pipeline: the 32-movie list with each
movie's candidate original songs, normalization/filter rules, and Spotify helpers.

"""
import base64, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / ".cache" / "disney"
CACHE.mkdir(parents=True, exist_ok=True)
CREDS_PATH = REPO / "spotify-creds.json"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

# id, display title, year, album search string, album regex (on normalized album name),
# album-exclude regex, remake-year windows to reject, candidate songs
# song entries: "Title" or ("Title", ["alias norm", ...], ["allowed tag words"])
MOVIES = [
 ("snowwhite", "Snow White and the Seven Dwarfs", 1937, "Snow White", r"^snow white and the seven dwarfs", r"", [(2024, 2026)], [
   "I'm Wishing", "With a Smile and a Song", "Whistle While You Work", "Heigh-Ho",
   ("The Silly Song", ["the silly song the dwarfs yodel song", "the dwarfs yodel song"], []),
   "Some Day My Prince Will Come", "Bluddle-Uddle-Um-Dum"]),
 ("pinocchio", "Pinocchio", 1940, "Pinocchio", r"^pinocchio", r"guillermo|del toro", [(2021, 2023)], [
   "When You Wish Upon a Star", "Little Wooden Head", "Give a Little Whistle",
   ("Hi-Diddle-Dee-Dee", ["hi diddle dee dee an actors life for me", "hididdledeedee"], []), "I've Got No Strings"]),
 ("cinderella", "Cinderella", 1950, "Cinderella", r"^cinderella", r"\bii\b|\biii\b|cinderella 2|cinderella 3|rodgers", [(2014, 2016), (2020, 2022)], [
   "A Dream Is a Wish Your Heart Makes", "Bibbidi-Bobbidi-Boo", "So This Is Love", "Sing Sweet Nightingale",
   "The Work Song", ("Cinderella", ["cinderella main title"], [])]),
 ("alice", "Alice in Wonderland", 1951, "Alice in Wonderland", r"^alice in wonderland", r"through the looking", [(2009, 2011), (2015, 2017)], [
   ("Alice in Wonderland", ["main title alice in wonderland"], []), "In a World of My Own", "I'm Late",
   ("The Unbirthday Song", ["a very merry unbirthday", "the unbirthday song"], []), "Painting the Roses Red",
   "All in the Golden Afternoon", ("How Do You Do and Shake Hands", ["tweedle dee and tweedle dum", "how d ye do and shake hands"], []),
   "The Walrus and the Carpenter", "Very Good Advice", ("A-E-I-O-U", ["aeiou", "a e i o u", "the caterpillar song"], [])]),
 ("lady", "Lady and the Tramp", 1955, "Lady and the Tramp", r"^lady and the tramp", r"\bii\b|scamp", [(2018, 2020)], [
   "Bella Notte", "He's a Tramp", "La La Lu", "What Is a Baby"]),
 ("poppins", "Mary Poppins", 1964, "Mary Poppins", r"^mary poppins", r"returns|london|cast recording", [], [
   "Sister Suffragette", "The Life I Lead", "The Perfect Nanny", "A Spoonful of Sugar", "Jolly Holiday",
   "Supercalifragilisticexpialidocious", "Stay Awake", "I Love to Laugh", "Feed the Birds",
   "Fidelity Fiduciary Bank", "Chim Chim Cher-ee", "Step in Time", "Let's Go Fly a Kite"]),
 ("junglebook", "The Jungle Book", 1967, "Jungle Book", r"^the jungle book", r"jungle book 2|\bii\b", [(2015, 2017)], [
   "The Bare Necessities", ("I Wan'na Be Like You", ["i wanna be like you", "i wan na be like you"], []),
   "Trust in Me", "Colonel Hathi's March", "That's What Friends Are For", "My Own Home"]),
 ("robinhood", "Robin Hood", 1973, "Robin Hood", r"^robin hood", r"prince of thieves|men in tights", [(1990, 1992), (2009, 2011), (2017, 2019)], [
   "Oo-De-Lally", "Not in Nottingham", "Love", "The Phony King of England", "Whistle-Stop"]),
 ("pooh", "The Many Adventures of Winnie the Pooh", 1977, "Winnie the Pooh", r"winnie the pooh", r"christopher robin|blood and honey|heffalump movie|piglet|tigger movie|pooh s grand", [(2010, 2012)], [
   "Winnie the Pooh", "Up, Down and Touch the Ground", "Rumbly in My Tumbly", "Little Black Rain Cloud",
   "Mind Over Matter", "A Rather Blustery Day", "The Wonderful Thing About Tiggers", "Heffalumps and Woozles",
   ("The Rain, Rain, Rain Came Down, Down, Down", ["the rain rain rain came down down down"], []), "Hip Hip Pooh-Ray"]),
 ("mermaid", "The Little Mermaid", 1989, "Little Mermaid", r"^the little mermaid", r"\bii\b|ariel|return to the sea", [(2022, 2024)], [
   "Fathoms Below", "Daughters of Triton", "Part of Your World", "Under the Sea", "Poor Unfortunate Souls",
   "Les Poissons", "Kiss the Girl"]),
 ("batb", "Beauty and the Beast", 1991, "Beauty and the Beast", r"^beauty and the beast", r"enchanted christmas|belle s magical|belles magical", [(2016, 2018)], [
   "Belle", "Gaston", "Be Our Guest", "Something There", "Beauty and the Beast",
   ("The Mob Song", ["the mob song", "kill the beast"], []), "Human Again"]),
 ("aladdin", "Aladdin", 1992, "Aladdin", r"^aladdin", r"return of jafar|king of thieves", [(2018, 2020)], [
   "Arabian Nights", "One Jump Ahead", "Friend Like Me", "Prince Ali", "A Whole New World"]),
 ("lionking", "The Lion King", 1994, "Lion King", r"^the lion king", r"\bii\b|simba|1 1 2|the gift|rhythm", [(2018, 2020)], [
   "Circle of Life", "I Just Can't Wait to Be King", "Be Prepared", "Hakuna Matata", "Can You Feel the Love Tonight"]),
 ("pocahontas", "Pocahontas", 1995, "Pocahontas", r"^pocahontas", r"\bii\b|journey to a new world", [], [
   "The Virginia Company", "Steady as the Beating Drum", "Just Around the Riverbend", "Listen with Your Heart",
   "Mine, Mine, Mine", "Colors of the Wind", "Savages", "If I Never Knew You"]),
 ("hunchback", "The Hunchback of Notre Dame", 1996, "Hunchback of Notre Dame", r"hunchback of notre dame", r"\bii\b|studio cast", [], [
   "The Bells of Notre Dame", "Out There", "Topsy Turvy", "God Help the Outcasts",
   ("Heaven's Light / Hellfire", ["heavens light hellfire", "hellfire", "heavens light"], []), "A Guy Like You", "The Court of Miracles"]),
 ("hercules", "Hercules", 1997, "Hercules", r"^hercules", r"", [], [
   "The Gospel Truth", "Go the Distance", "One Last Hope", "Zero to Hero", "I Won't Say (I'm in Love)", "A Star Is Born"]),
 ("mulan", "Mulan", 1998, "Mulan", r"^mulan", r"\bii\b", [(2019, 2021)], [
   "Honor to Us All", "Reflection", "I'll Make a Man Out of You", "A Girl Worth Fighting For", "True to Your Heart"]),
 ("tarzan", "Tarzan", 1999, "Tarzan", r"^tarzan", r"legend of tarzan", [], [
   "Two Worlds", "You'll Be in My Heart", "Son of Man", "Trashin' the Camp", "Strangers Like Me"]),
 ("brotherbear", "Brother Bear", 2003, "Brother Bear", r"^brother bear", r"brother bear 2|\bii\b", [], [
   "Great Spirits", "On My Way", "Transformation", "Welcome", "No Way Out", "Look Through My Eyes"]),
 ("goofy", "A Goofy Movie", 1995, "Goofy Movie", r"goofy movie", r"extremely", [], [
   "After Today", "Stand Out", "On the Open Road", "Lester's Possum Park", ("Eye to Eye", ["i2i", "eye to eye"], [])]),
 ("nightmare", "The Nightmare Before Christmas", 1993, "Nightmare Before Christmas", r"nightmare before christmas", r"revisited", [], [
   "This Is Halloween", "Jack's Lament", "What's This?", "Town Meeting Song", "Jack's Obsession",
   "Kidnap the Sandy Claws", "Making Christmas", "Oogie Boogie's Song", "Sally's Song", "Poor Jack"]),
 ("ptf", "The Princess and the Frog", 2009, "Princess and the Frog", r"princess and the frog", r"", [], [
   "Down in New Orleans", "Almost There", "Friends on the Other Side", "When We're Human", "Gonna Take You There",
   "Ma Belle Evangeline", "Dig a Little Deeper", "Never Knew I Needed"]),
 ("tangled", "Tangled", 2010, "Tangled", r"^tangled", r"ever after|series|before ever", [], [
   ("When Will My Life Begin", ["when will my life begin"], []), "Mother Knows Best", "I've Got a Dream", "I See the Light",
   "Healing Incantation", "Something That I Want"]),
 ("frozen", "Frozen", 2013, "Frozen", r"^frozen", r"frozen ii|frozen 2|fever|olaf|northern lights", [], [
   "Frozen Heart", "Do You Want to Build a Snowman?", "For the First Time in Forever", "Love Is an Open Door", "Let It Go",
   ("Reindeer(s) Are Better Than People", ["reindeers are better than people", "reindeer are better than people"], []),
   "In Summer", "Fixer Upper"]),
 ("moana", "Moana", 2016, "Moana", r"^moana", r"moana 2|\bii\b", [(2025, 2027)], [
   "Where You Are", "How Far I'll Go", "We Know the Way", "You're Welcome", "Shiny",
   "I Am Moana (Song of the Ancestors)", "Know Who You Are", "Tulou Tagaloa", "An Innocent Warrior", "Logo Te Pate"]),
 ("coco", "Coco", 2017, "Coco", r"^coco( |$)", r"chanel|avant", [], [
   ("Remember Me", ["remember me"], ["lullaby", "duo", "dúo", "ernesto de la cruz", "reunion"]), "Un Poco Loco",
   "The World Es Mi Familia", "La Llorona", "Everyone Knows Juanita", "Proud Corazón"]),
 ("frozen2", "Frozen II", 2019, "Frozen II", r"^frozen (ii|2)", r"", [], [
   "All Is Found", "Some Things Never Change", "Into the Unknown", "When I Am Older", "Lost in the Woods",
   "Show Yourself", "The Next Right Thing"]),
 ("encanto", "Encanto", 2021, "Encanto", r"^encanto", r"hollywood bowl", [], [
   "The Family Madrigal", "Waiting on a Miracle", "Surface Pressure", "We Don't Talk About Bruno",
   "What Else Can I Do?", "Dos Oruguitas", "All of You", "Colombia, Mi Encanto"]),
 ("wish", "Wish", 2023, "Wish", r"^wish( |$)", r"", [], [
   "Welcome to Rosas", "At All Costs", "This Wish", "I'm a Star", "Knowing What I Know Now", "This Is the Thanks I Get?!"]),
 ("moana2", "Moana 2", 2024, "Moana 2", r"^moana 2", r"", [], [
   ("Tulou Tagaloa (Sei e Va'ai Mai)", ["tulou tagaloa"], []), "We're Back", "Beyond", "What Could Be Better Than This?",
   "Get Lost", "Can I Get a Chee Hoo?", "Finding the Way", "Mana Vavau"]),
 ("mufasa", "Mufasa: The Lion King", 2024, "Mufasa", r"^mufasa", r"", [], [
   "Milele", "I Always Wanted a Brother", "Bye Bye", "Tell Me It's You", "We Go Together", "Brother Betrayed", "Ngomso"]),
 ("enchanted", "Enchanted", 2007, "Enchanted", r"^enchanted( |$)", r"wilds", [], [
   "True Love's Kiss", "Happy Working Song", "That's How You Know", "So Close", "Ever Ever After"]),
 # ---- song-mode-only extras: one iconic song from movies outside the 32 soundtracks ----
 ("dalmatians", "101 Dalmatians", 1961, "101 Dalmatians", r"101 dalmatians|one hundred and one dalmatians", r"102|ii|series|patch", [(1995, 1997), (2020, 2022)], [
   "Cruella De Vil"]),
 ("peterpan", "Peter Pan", 1953, "Peter Pan", r"^peter pan", r"wendy|return to never|hook", [(2022, 2024)], [
   ("You Can Fly! You Can Fly! You Can Fly!", ["you can fly you can fly you can fly", "you can fly"], [])]),
 ("aristocats", "The Aristocats", 1970, "Aristocats", r"aristocats", r"", [], [
   ("Ev'rybody Wants to Be a Cat", ["everybody wants to be a cat", "evrybody wants to be a cat"], [])]),
 ("dumbo", "Dumbo", 1941, "Dumbo", r"^dumbo", r"", [(2018, 2020)], [
   "Baby Mine"]),
 ("sleepingbeauty", "Sleeping Beauty", 1959, "Sleeping Beauty", r"^sleeping beauty", r"", [(2013, 2015)], [
   "Once Upon a Dream"]),
]
# Movies that only contribute songs to the songs-only bracket (not ranked as soundtracks)
SONGS_ONLY = {"dalmatians", "peterpan", "aristocats", "dumbo", "sleepingbeauty"}

GLOBAL_ALBUM_BAD = re.compile(
    r"karaoke|sing ?-?along|singalong|lullab|piano|instrumental|storyteller|read ?-?along|story|music box|jazz|lo ?-?fi|"
    r"tribute|a ?cappella|acapella|broadway|stage|musical|\blive\b|in concert|hollywood bowl|reimagin|orchestral|symphon|"
    r"japanese|japan|deutsch|espanol|latino|castellano|francais|italiano|portugues|brasil|banda sonora|bande originale|"
    r"colonna sonora|trilha sonora|film-soundtrack|filmsoundtrack|soundtrack/j|chinese|mandarin|korean|cover|relax|sleep|"
    r"spa |baby|kids sing|workout|remix|dance mix|ukulele|guitar|cello|strings|harp|8-bit|8 bit|chill")
GLOBAL_TRACK_BAD = re.compile(
    r"instrumental|karaoke|sing ?-?along|demo|work tape|outtake|japanese|japonais|espanol|deutsch|italiano|francais|"
    r"remix|acoustic|lo ?-?fi|\blive\b|piano|lullaby|reprise|underscore|score|commentary|dialogue|bonus|cut song|"
    r"storyteller|sped up|slowed|a cappella|acapella")
BAD_ARTISTS = re.compile(r"manson|fall out boy|panic|fiona apple|amy lee|evanescence|she wants revenge|plain white|"
                         r"rise against|flyleaf|korn|karaoke|lullaby|sleep|piano|lofi|lo-fi|tribute|kidz bop", re.I)
POPISH = re.compile(r"single version|end credit|end title|pop version|radio edit|from the end credits")


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_album(s):
    s = strip_accents(s).lower().replace("’", "'").replace("'", " ")
    s = re.sub(r"[^a-z0-9/ ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_title(s):
    s = strip_accents(s).lower().replace("’", "'").replace("‘", "'")
    s = re.split(r"\s+-\s+", s)[0]
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    s = s.replace("/", " ").replace("'", "")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def get_token():
    CREDS = json.load(open(CREDS_PATH))
    auth = base64.b64encode(f"{CREDS['client_id']}:{CREDS['client_secret']}".encode()).decode()
    req = urllib.request.Request("https://accounts.spotify.com/api/token", data=b"grant_type=client_credentials",
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"})
    return json.loads(urllib.request.urlopen(req).read())["access_token"]


TOKEN = None  # fetched on first request
_last = [0.0]


def pace(dt=0.34):
    w = dt - (time.time() - _last[0])
    if w > 0:
        time.sleep(w)
    _last[0] = time.time()


def sp_get(url):
    global TOKEN
    if TOKEN is None:
        TOKEN = get_token()
    for i in range(5):
        pace()
        try:
            r = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
            return json.loads(urllib.request.urlopen(r, timeout=15).read())
        except urllib.error.HTTPError as e:
            if e.code == 401:
                TOKEN = get_token(); continue
            if e.code in (429, 500, 502, 503, 504):
                ra = int(e.headers.get("Retry-After", "0") or 0)
                if ra > 120:
                    sys.exit(f"Rate limited for {ra}s, aborting")
                time.sleep(max(ra, 3 * (i + 1))); continue
            print("HTTP", e.code, url, file=sys.stderr)
            return None
        except Exception as e:
            time.sleep(2 * (i + 1))
    return None


def fetch_embed(tid):
    url = f"https://open.spotify.com/embed/track/{tid}"
    for i in range(3):
        pace()
        try:
            page = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=12).read().decode()
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
            if not m:
                return {}
            ent = json.loads(m.group(1))["props"]["pageProps"]["state"]["data"]["entity"]
            prev = ((ent.get("audioPreview") or {}).get("url") or "").split("?")[0]
            imgs = (ent.get("visualIdentity") or {}).get("image") or []
            pic = next((im["url"] for im in imgs if "00001e02" in im.get("url", "")), imgs[0]["url"] if imgs else "")
            return {"preview": prev, "picture": pic}
        except Exception:
            time.sleep(2 * (i + 1))
    return {}


def album_ok(movie, album):
    _, _, year, _, rx, ex, windows, _ = movie
    an = norm_album(album.get("name", ""))
    if not re.search(rx, an):
        return False
    if ex and re.search(ex, an):
        return False
    if GLOBAL_ALBUM_BAD.search(an):
        return False
    ry = int((album.get("release_date") or "0")[:4] or 0)
    if ry and ry < year - 1:
        return False
    for a, b in windows:
        if a <= ry <= b:
            return False
    return True
