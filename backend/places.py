"""Offline, ID-based birthplace resolution from GeoNames populated places."""
import json
import sqlite3
import tempfile
import unicodedata
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from threading import Lock

import geonamescache
import ijson


DATA = Path(geonamescache.__file__).parent / "data"
REGIONS = Path(__file__).parent / "geodata/admin1CodesASCII.txt"
CACHE = Path(__file__).resolve().parents[1] / ".runtime/places-v1-geonamescache-3.0.2.sqlite"
BUILD_LOCK = Lock()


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
