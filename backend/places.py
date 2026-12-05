"""Offline, ID-based birthplace resolution from GeoNames populated places."""
import json
import re
import sqlite3
import tempfile
import unicodedata
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from threading import Lock

import geonamescache
import ijson

from .knowledge import WORD, forms, words


DATA = Path(geonamescache.__file__).parent / "data"
REGIONS = Path(__file__).parent / "geodata/admin1CodesASCII.txt"
CACHE = Path(__file__).resolve().parents[1] / ".runtime/places-v1-geonamescache-3.0.2.sqlite"
BUILD_LOCK = Lock()
# GeoNames data is under CC BY 4.0: anything that shows it must credit GeoNames (INTERFACE_CONTRACTS.md, "Credits").
ATTRIBUTION = json.loads((Path(__file__).parent / "geodata/attribution.json").read_text(encoding="utf-8"))


def key(value):
    # Keep vowel signs in Bengali and other non-Latin scripts.
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


@lru_cache(maxsize=1)
def database():
    with BUILD_LOCK:
        if CACHE.exists():
            return CACHE
        CACHE.parent.mkdir(exist_ok=True)
        countries = json.loads((DATA / "countries.json").read_text(encoding="utf8"))
        regions = {line.split("\t")[0]:line.split("\t")[1] for line in REGIONS.read_text(encoding="utf8").splitlines()}
        with tempfile.NamedTemporaryFile(dir=CACHE.parent, suffix=".sqlite", delete=False) as temp:
            temp_path = Path(temp.name)
        try:
            with closing(sqlite3.connect(temp_path)) as db:
                db.execute("CREATE TABLE place (id INTEGER PRIMARY KEY,name TEXT,region TEXT,country TEXT,cc TEXT,lat REAL,lon REAL,zone TEXT,pop INTEGER)")
                db.execute("CREATE TABLE alias (term TEXT, id INTEGER)")
                with (DATA / "cities500.json").open("rb") as source:
                    for _, row in ijson.kvitems(source,"", use_float=True):
                        ident = row["geonameid"]
                        cc = row["countrycode"]
                        region = regions.get(f"{cc}.{row['admin1code']}", row["admin1code"])
                        db.execute("INSERT INTO place VALUES (?,?,?,?,?,?,?,?,?)",
                                   (ident,row["name"],region,countries.get(cc,{}).get("name",cc),cc,row["latitude"],
                                    row["longitude"],row["timezone"],row["population"]))
                        terms = {key(n) for n in [row["name"],*row["alternatenames"]] if n}
                        db.executemany("INSERT INTO alias VALUES (?,?)", ((n,ident) for n in terms))
                db.execute("CREATE INDEX place_alias ON alias(term,id)")
                db.commit()
            temp_path.replace(CACHE)
        finally:
            temp_path.unlink(missing_ok=True)
        return CACHE


@lru_cache(maxsize=1)
def countries():
    rows = json.loads((DATA / "countries.json").read_text(encoding="utf8")).values()
    return frozenset(key(row["name"]) for row in rows)


def is_country(name):
    """Some country names are also aliases of unrelated towns, so a bare one is not a city."""
    return key(name) in countries()


def search(query):
    terms = [key(part) for part in query.split(",") if key(part)]
    if not terms or len(terms[0]) < 2:
        return []
    name,*qualifiers = terms
    with closing(sqlite3.connect(database())) as db:
        db.row_factory = sqlite3.Row
        sql = """SELECT p.*, MAX(a.term=?) AS exact FROM alias a JOIN place p ON p.id=a.id
                 WHERE a.term>=? AND a.term<?"""
        args = [name,name,name+chr(0x10ffff)]
        for qualifier in qualifiers:
            sql += " AND (lower(p.region)=? OR lower(p.country)=? OR lower(p.cc)=?)"
            args.extend([qualifier]*3)
        sql += " GROUP BY p.id ORDER BY exact DESC, p.pop DESC, p.id LIMIT 12"
        return [dict(row) for row in db.execute(sql,args)]


def resolve(ident):
    with closing(sqlite3.connect(database())) as db:
        return db.execute("SELECT name,lat,lon,zone FROM place WHERE id=?", (ident,)).fetchone()


# Cities recognised by name anywhere in a message

QUALIFIERS = {
    "Kolkata": ("india", "west bengal", "ভারত", "পশ্চিমবঙ্গ"), "Dhaka": ("bangladesh", "বাংলাদেশ"),
    "Sydney": ("australia", "nsw", "new south wales"), "London": ("england", "uk", "united kingdom")}
# Words that join a city to the word beyond them, which is then checked instead.
JOINING = frozenset(words("in at on for of and or the a s m আর ও এবং বা জন্য"))
# Words that cannot be part of a place name. Any other word beside a city might change which place is meant.
ORDINARY = frozenset(words("""
    what whats which when is are was be i am my me we you please kindly tell give show find get calculate check look up
    today tonight now tomorrow date day time city place calendar daily current using with about want need know live living can could would
    panjika panjiqa ponjika panchang panchanga tithi nakshatra yoga karana sunrise
    birth born birthplace chart natal dasha ascendant make am pm hello hi stella english bengali bangla hindi
    te aj aaj ajke ajker ekhon ki er amar bolo bolun dao din
    আজ আজকে আজকের এখন এখনকার কী কি কোন কত থাকি বলো বলুন বলবেন দাও দিন দেখাও দেখান চাই আমি আমার আমাকে তারিখ সময় শহর বাংলায়
    পঞ্জিকা পঞ্জীকা তিথি নক্ষত্র যোগ করণ সূর্যোদয় জন্ম জন্মছক জন্মকুণ্ডলী জন্মসময় জন্মতারিখ জন্মস্থান লগ্ন দশা নমস্কার"""))


def clean(text):
    """Text whose words and positions agree with the word matching used here."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFKC", text))


def stands_alone(text, start, end):
    """Whether the words around ``text[start:end]`` are ordinary ones that cannot rename the place."""
    # A full stop before a lower-case word may be a slip inside a place name: london. ontario.
    sentence_ends = r"[?!।]|\.(?!\s*[a-z])"
    before = WORD.findall(re.split(sentence_ends, text[:start])[-1])
    after = WORD.findall(re.split(sentence_ends, text[end:], maxsplit=1)[0])
    for side in (reversed(before), after):
        word = next((w for w in map(str.casefold, side) if w not in JOINING), None)
        if word and not word.isdigit() and not forms(word) & ORDINARY:
            return False
    return True


def familiar_cities(text, presets):
    """``(start, end, label)`` for each preset city in cleaned text.

    The label is None when the wording may mean another place, such as London Ontario, New London
    or Londonderry. The caller must then ask instead of using the preset.
    """
    found = []
    for match in WORD.finditer(text):
        word = match[0].casefold()
        for label, (names, *_) in presets.items():
            names = set(names.split("|"))
            if not any(name in word for name in names):
                continue
            # Banglish case endings join the city name: kolkatay, kolkatate.
            exact = forms(word) & names or any(word == name + end for name in names for end in ("y", "te", "e"))
            end = match.end()
            for qualifier in QUALIFIERS.get(label, ()):
                known = re.compile(r"[\s,]+" + re.escape(clean(qualifier)) + r"(?![\w\u0980-\u09ff])", re.I).match(text, match.end())
                end = max(end, known.end() if known else 0)
            found.append((match.start(), end, label if exact and stands_alone(text, match.start(), end) else None))
    return found
