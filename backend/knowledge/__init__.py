"""Versioned, character-scoped knowledge with sources, read from the JSON files in this folder.

A passage is served only when it, its source and both of their character lists allow it.
Set "enabled" to false to withdraw one passage, or a source and everything that cites it.
"""
import json
import logging
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FOLDER = Path(__file__).parent
log = logging.getLogger("stella.knowledge")


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(Record):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)  # Shown as the citation.
    work: str
    author: str | None
    publisher: str
    published: date | None
    language: str
    tradition: str
    region: str
    url: str = Field(pattern=r"^https://")
    licence: str = Field(min_length=1)
    use: Literal["reference-only", "public-domain", "licensed", "restricted"]
    status: Literal["candidate", "checked"]  # "checked" means the page was read, not expert approval.
    accessed: date
    characters: frozenset[str]
    enabled: bool

    @property
    def servable(self):
        return self.enabled and self.status == "checked" and self.use != "restricted"


class Passage(Record):
    id: str  # Permanent. Raise the revision when the wording changes.
    concept: str = Field(min_length=1)
    revision: int = Field(ge=1)
    source: str
    locator: str = Field(min_length=1)
    authorship: Literal["application-authored summary", "quotation"]
    checked: date | None  # When the wording was compared with the source.
    expert_review: date | None
    bengali_review: date | None
    enabled: bool
    aliases: tuple[str, ...] = Field(min_length=1)  # Each is a set of words the question must contain.
    excludes: tuple[str, ...] = ()  # Matched as spelled, so that Koran can be excluded without excluding koron.
    ambiguous: bool = False  # Needs Panjika context, because the words have common other meanings.
    general: bool = False  # Used only when nothing more specific matches.
    en: str = Field(min_length=1)
    bn: str = Field(min_length=1)
    # Filled in by the loader from the source and collection.
    characters: frozenset[str] = frozenset()
    source_title: str = ""
    source_url: str = ""

    def text(self, bengali):
        return self.bn if bengali else self.en


class Collection(Record):
    collection: str = Field(pattern=r"^[a-z0-9-]+$")
    version: int = Field(ge=1)
    characters: frozenset[str]
    context: tuple[str, ...]
    passages: tuple[Passage, ...]

    @model_validator(mode="after")
    def unique_records(self):
        ids = [p.id for p in self.passages]
        if len(set(ids)) != len(ids) or not all(re.fullmatch(re.escape(self.collection) + ":[a-z0-9-]+", i) for i in ids):
            raise ValueError("Passage ids must be unique and start with the collection name.")
        aliases = [frozenset(words(a)) for p in self.passages for a in p.aliases]
        if len(set(aliases)) != len(aliases) or not all(aliases):
            raise ValueError("An alias must contain words and belong to one passage.")
        return self


# Words. Python's \w omits Bengali vowel signs, so the whole Bengali block is included.
WORD = re.compile(r"[\wঀ-৿]+")
# Endings use the same decomposed spelling of য় that words() produces.
BENGALI_ENDINGS = tuple(unicodedata.normalize("NFC", end) for end in (
    "গুলির", "গুলোর", "গুলি", "গুলো", "টির", "টার", "ের", "টি", "টা", "তে", "কে", "য়", "র", "ে", "ও", "ই"))
SOUNDS = (("ksh", "k"), ("kkh", "k"), ("kh", "k"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("gh", "g"), ("jh", "j"),
          ("sh", "s"), ("ee", "i"), ("oo", "u"), ("q", "k"), ("w", "b"), ("v", "b"), ("o", "a"))


def words(text):
    return WORD.findall(unicodedata.normalize("NFC", unicodedata.normalize("NFKC", text)).casefold())


def sound(word):
    """One key for common Roman spellings of a Bengali word: nakshatra, nokkhotro, nokhotro."""
    for spelling, key in SOUNDS:
        word = word.replace(spelling, key)
    return re.sub(r"(.)\1+", r"\1", word)


def forms(word):
    """A question word and what remains after one Bengali ending, English plural or Banglish genitive."""
    if word.isascii():
        found = {word, *(word[:-len(end)] for end in ("s", "r", "er") if word.endswith(end) and len(word) - len(end) >= 3)}
        # Short words share too many sound keys with ordinary English.
        return found | {"~" + sound(w) for w in found if len(w) >= 5}
    return {word, *(word[:-len(end)] for end in BENGALI_ENDINGS if word.endswith(end) and len(word) - len(end) >= 3)}


def contains(phrase, question_forms):
    return all(w in question_forms or (w.isascii() and len(w) >= 5 and "~" + sound(w) in question_forms) for w in words(phrase))


class Library:
    def __init__(self, folder=FOLDER):
        """A broken collection is left out and logged, so it cannot take chat down with it."""
        sources = {}
        for item in json.loads((folder / "sources.json").read_text(encoding="utf-8")):
            source = Source.model_validate(item)
            if source.id in sources:
                raise ValueError(f"Duplicate source {source.id}")
            sources[source.id] = source
        self.sources, self.passages, self.context, self.versions, self.errors = sources, {}, {}, {}, {}
        for path in sorted(folder.glob("*.json")):
            if path.name == "sources.json":
                continue
            try:
                self._add(Collection.model_validate_json(path.read_text(encoding="utf-8")))
            except (ValueError, KeyError) as error:
                self.errors[path.name] = str(error)
                log.error("Knowledge collection %s was not loaded: %s", path.name, type(error).__name__)

    def _add(self, collection):
        if collection.collection in self.versions:
            raise ValueError(f"Duplicate collection {collection.collection}")
        ready = {}
        for passage in collection.passages:
            source = self.sources[passage.source]
            if passage.authorship == "quotation" and source.use not in ("public-domain", "licensed"):
                raise ValueError(f"{passage.id} quotes a source without permission to reproduce it.")
            if passage.enabled and passage.checked and source.servable:
                ready[passage.id] = passage.model_copy(update={
                    "characters": collection.characters & source.characters,
                    "source_title": source.title, "source_url": source.url})
        self.passages.update(ready)
        self.context.update(dict.fromkeys(ready, collection.context))
        self.versions[collection.collection] = collection.version

    def resolve(self, passage_id, character):
        """The passage with this id, or None when it is unknown, withdrawn or outside the character's scope."""
        passage = self.passages.get(passage_id)
        return passage if passage and character in passage.characters else None

    def named(self, question, character):
        """Permitted passages whose concept the question names, each with the alias words that matched."""
        present = set().union(*map(forms, words(question)))
        found = []
        for passage in self.passages.values():
            if character not in passage.characters or any(present.issuperset(words(word)) for word in passage.excludes):
                continue
            matched = [frozenset(words(alias)) for alias in passage.aliases if contains(alias, present)]
            if matched:
                found.append((passage, max(matched, key=len)))
        return found, present

    def retrieve(self, question, character, limit=3):
        """The most specific permitted passages the question names, in collection order."""
        found, present = self.named(question, character)
        certain = any(not p.ambiguous and not p.general for p, _ in found)
        found = [(p, alias) for p, alias in found if not p.ambiguous or certain
                 or any(contains(word, present) for word in self.context[p.id])]
        if any(not p.general for p, _ in found):
            found = [(p, alias) for p, alias in found if not p.general]
        # "Fixed karana" is about the kinds of karana, so it replaces the plain karana passage.
        return [p for p, alias in found if not any(alias < other for _, other in found)][:limit]
