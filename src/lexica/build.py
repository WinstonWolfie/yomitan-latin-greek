import bisect
import re
import sys
import unicodedata as ud
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from cleanup import clean_gloss
from core import greek, hentry, latin, load_h, nfc, read, strip

from yomitan_bank import write_dictionary

base = "https://latin-dict.github.io/Schrevel1831/"
hes = "https://dmhruprecht.github.io/hesychius/"
src = "https://github.com/nikita-moor/latin-dictionary/tree/master/LopezPozo1997"


def scanindex(lang):
    raw = Path(lang + ".js").read_text("utf8").split("=", 1)[1]
    return sorted(
        (k.replace(" ", "").replace("ς", "σ"), int(n))
        for k, n in re.findall(r'"([^"]+)":\s*(\d+)', raw)
    )


indexes = {k: scanindex(k) for k in ["lat", "grc"]}


def scan(w, lang):
    key = greek(w) if lang == "grc" else latin(w).replace("u", "v")
    idx = indexes[lang]
    page = idx[max(0, bisect.bisect_right(idx, (key, 999)) - 1)][1]
    return base + f"{page:04}.png"


def link(label, url):
    return {"tag": "a", "content": label, "href": url}


def render(k, desc, lang, mono):
    lemma = k.split(" (", 1)[0] if lang == "lat" else k
    links = []
    if lang == "lat":
        query = quote(strip(lemma), safe="")
        links.extend(
            [
                link(
                    "Forcellini ↗",
                    "https://www.lexica.linguax.com/forc2.php?searchedLG=" + query,
                ),
                " · ",
            ]
        )
    elif mono and k in source_heads:
        links.extend([link("Ἡσύχιος ↗", hes + "#q=" + quote(k, safe="")), " · "])
    links.append(
        link("Logeion ↗", "https://logeion.uchicago.edu/" + quote(lemma, safe=""))
    )
    if not mono:
        links.extend([" · ", link("Schrevel ≈", scan(lemma, lang))])
    return [{"type": "structured-content", "content": [desc + "\n", *links]}]


def greek_aliases(w):
    for a in {w, *forms.get(w, ())}:
        yield a
        yield strip(a)
        yield nfc(re.sub("[\u0313\u0314\u0345\u0308]", "", ud.normalize("NFD", a)))
        if "\u0301" in ud.normalize("NFD", a)[-3:]:
            yield nfc(re.sub("\u0301(?=\u0345?ς?$)", "\u0300", ud.normalize("NFD", a)))


# Numbered macronizer lemmas distinguish homographs. An unmarked form
# may match two entries, but their distinct inflections must stay separate.
IDENTITIES = {
    "liber": "liber4",
    "līber": "liber",
    "volo (volare)": "volo2",
    "labor": "labor2",
    "occīdō": "occido",
    "occidō": "occido2",
    "lego": "lego2",
    "dico": "dico2",
}


def latforms(keys):
    out = defaultdict(set)
    heads = {}
    for key in keys:
        base = key.split(" (")[0]
        identity = latin(IDENTITIES.get(key, key))
        if identity in heads:
            raise ValueError(f"Ambiguous morphology for {key}")
        heads[identity] = key
        out[key].update([base, strip(base), latin(base), base.replace("j", "i")])
    for line in open("macrons.txt", encoding="utf8"):
        a, _, b, m, *_ = line.rstrip().split("\t")
        k = heads.get(latin(b))
        if k and b.islower() and a.isascii() and a.isalpha():
            out[k].add(a)
            marked = nfc(m.lower().replace("^", "").replace("_", "\u0304"))
            if marked.isalpha() and strip(marked) == a:
                out[k].add(marked)
    return out


def make(name, title, lang, target, data):
    mono = lang == target
    meta = dict(
        title=title,
        revision="2026.12.28.2",
        sequenced=True,
        sourceLanguage="la" if lang == "lat" else "grc",
        targetLanguage=target,
        author="Ἡσύχιος ὁ Ἀλεξανδρεύς" if mono else "Francisco López Pozo · adaptation",
        url=hes if mono else src,
        description="Γλῶσσαι μετὰ προσθηκῶν."
        if mono
        else "Possible equivalents in selected senses only. Automatic matches checked against LSJ and Lewis & Short. Approximate Schrevel page links. Includes editorial pairs.",
        attribution=(
            "Greek Wikisource contributors, Γλώσσαι, via dmhruprecht/hesychius. CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/ — normalized and supplemented, damaged passages and sigla omitted."
            if mono
            else "Adapted from López Pozo, Diccionario Español-Griego-Latín (1997), nikita-moor/latin-dictionary. Page index latin-dict/Schrevel1831. Latin forms from latin-macronizer. Alignment checked using PerseusDL/lexica (LSJ and Lewis & Short)."
        )
        + " Greek inflections from PhVerkerk/Eulexis_off_line, analyses_gr.txt.",
    )
    keys = sorted(data)
    lat = latforms(keys) if lang == "lat" else {}

    # Keep every headword. When two variants have exactly the same gloss,
    # avoid sending the same lookup to both. Prefer an exact headword match.
    seen = defaultdict(set)
    for word, definition in data.items():
        seen[definition].add(word)

    def aliases(k):
        candidates = lat[k] if lat else set(greek_aliases(k))
        used = seen[data[k]]
        unique = candidates - used
        used.update(unique)
        return unique

    write_dictionary(
        name, meta, keys, aliases, lambda k: render(k, data[k], lang, mono)
    )


pairs = read("pairs.json")
if "la" in sys.argv:
    make(
        "Latino-Graecum",
        "Lexicon Latino-Graecum",
        "lat",
        "grc",
        {a: ", ".join(ws) for a, ws in pairs.items()},
    )
if "grc" in sys.argv or "mono" in sys.argv:
    forms = read("forms.json")
if "grc" in sys.argv:
    rev = defaultdict(list)
    for a, ws in pairs.items():
        for w in ws:
            rev[w].append(a)
    make(
        "Graeco-Latinum",
        "Lexicon Graeco-Latinum",
        "grc",
        "la",
        {w: ", ".join(ls) for w, ls in rev.items()},
    )
if "mono" in sys.argv:
    d = defaultdict(list)
    for item in load_h():
        k = hentry(item)
        text = clean_gloss(item["t"])
        if text and re.search("[α-ω]", strip(k)) and not re.search(r"†|…|\.{2,}", k):
            d[k].append(text)
    source_heads = set(d)
    gloss = {k: "\n".join(dict.fromkeys(v)) for k, v in d.items()}
    for line in (
        (Path(__file__).resolve().parents[2] / "data/lexica/supplement.txt")
        .read_text("utf-8-sig")
        .splitlines()
    ):
        k, t = line.split(" ", 1)
        gloss[k] = "\n".join(dict.fromkeys([t, *d.get(k, [])]))
    make("Hesychius", "Ἡσύχιος · Γλῶσσαι", "grc", "grc", gloss)
