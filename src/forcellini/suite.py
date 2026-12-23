"""Build the three Forcellini companions from the curated files only."""

import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from yomitan_bank import write_dictionary

DATA = Path(__file__).resolve().parents[2] / "data" / "forcellini"
URL = "https://www.lexica.linguax.com/forc2.php?searchedLG="


def lines(name):
    return (DATA / name).read_text("utf-8-sig").splitlines()


def plain(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.lower())
        if not unicodedata.combining(c)
    )


def key(text):
    return plain(text).replace("j", "i").replace("v", "u")


def content(lemma, body):
    link = {
        "tag": "a",
        "href": URL + quote(lemma),
        "content": f"{quantities.get(key(lemma), lemma)} ↗",
    }
    return [{"type": "structured-content", "content": [body + "\n", link]}]


def make(name, description, entries):
    meta = dict(
        title="Forcellini · " + name,
        sourceLanguage="la",
        targetLanguage="mul" if name == "Translationes" else "la",
        description=description,
        author="Forcellini · cura recentior",
        url=URL.split("?")[0],
        attribution="Editorial study notes and cited classical texts. Headword quantities from nkprasad12/forcellini-words. Inflections from Alatius/latin-macronizer. Full entries at Lexica Linguax.",
    )
    write_dictionary(
        "Forcellini-" + name,
        meta,
        entries,
        lambda w: forms[key(w)],
        lambda w: content(w, entries[w]),
    )


definitions = dict(line.split(" ", 1) for line in lines("glosses.txt"))
figurative = dict(line.split(" ", 1) for line in lines("figurative.txt"))
grammar = {}
translations = {}
for line in lines("additions.txt"):
    lemma, grammar[lemma], it, fr, en, de, es, gr = line.split("|")
    translations[lemma] = (
        f"It. {it}\nFr. {fr}\nHisp. {es}\nGerm. {de}\nAngl. {en}\nGr. {gr}"
    )

latin = {}
for lemma in definitions.keys() | figurative.keys():
    parts = [grammar.get(lemma), definitions.get(lemma)]
    if lemma in figurative:
        parts.append("Translate · " + figurative[lemma])
    latin[lemma] = "\n".join(p for p in parts if p)
quotes = defaultdict(list)
for line in lines("citations.txt"):
    words, ref, text = line.split("|")
    for lemma in words.split():
        quotes[lemma].append(f"{ref} — {text}")
examples = {k: "\n".join(v) for k, v in quotes.items()}

forms = {key(k): {key(k)} for k in latin.keys() | translations.keys() | examples.keys()}
quantities = {}
for line in Path("words").read_text("utf8").splitlines():
    if " => " not in line:
        continue
    head = line.split(" => ", 1)[1].split()[0].strip(".,()[]*")
    k = key(head)
    if k in forms:
        quantities.setdefault(k, head)
        forms[k].add(plain(head))
with open("macrons.txt", encoding="utf8") as source:
    for line in source:
        form, _, lemma, marked, *_ = line.rstrip().split("\t")
        k = key(lemma.strip("0123456789"))
        if k not in forms or not form.isascii() or not form.isalpha():
            continue
        forms[k].add(form)
        marked = unicodedata.normalize(
            "NFC", marked.lower().replace("^", "").replace("_", "\u0304")
        )
        if marked.isalpha() and plain(marked) == form:
            forms[k].add(marked)

make("Latinum", "Definitiones et notae grammaticae.", latin)
make("Exempla", "Exempla cum locis.", examples)
make("Translationes", "Interpretationes variis linguis.", translations)
