import bisect
import json
import re
import sys
import unicodedata as ud
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

import fastjsonschema
from core import greek, hentry, latin, load_h, nfc, read, strip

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
    if mono:
        links = (
            [link("Ἡσύχιος ↗", hes + "#q=" + quote(k))]
            if "Ἡσύχιος" in desc
            else [link("Λεξικόν ↗", "https://el.wiktionary.org/wiki/" + quote(k))]
        )
    else:
        links = [
            link("Logeion ↗", "https://logeion.uchicago.edu/" + quote(k)),
            "   ·   ",
            link("Schrevel 1831 ≈", scan(k, lang)),
        ]
    return [{"type": "structured-content", "content": [k + "\n" + desc + "\n", *links]}]


def greek_aliases(w):
    for a in {w, *forms.get(w, ())}:
        yield a
        yield strip(a)
        yield nfc(re.sub("[\u0313\u0314\u0345\u0308]", "", ud.normalize("NFD", a)))
        if "\u0301" in ud.normalize("NFD", a)[-3:]:
            yield nfc(re.sub("\u0301(?=\u0345?ς?$)", "\u0300", ud.normalize("NFD", a)))


def latforms(keys):
    out = defaultdict(set)
    for key in keys:
        out[latin(key)].update([key, latin(key), key.replace("j", "i")])
    for line in open("macrons.txt", encoding="utf8"):
        a, _, b, m, *_ = line.rstrip().split("\t")
        k = latin(b.strip("0123456789"))
        if k in out and a.isascii() and a.isalpha():
            out[k].add(a)
            marked = nfc(m.lower().replace("^", "").replace("_", "\u0304"))
            if marked.isalpha() and strip(marked) == a:
                out[k].add(marked)
    return out


def schema(k):
    return fastjsonschema.compile(read(k + ".schema"))


ic, tc = schema("index"), schema("term")


def make(name, title, lang, target, data):
    mono = lang == target
    meta = dict(
        title=title,
        format=3,
        revision="2026.12.23.1",
        sequenced=True,
        sourceLanguage="la" if lang == "lat" else "grc",
        targetLanguage=target,
        author="Ἡσύχιος ὁ Ἀλεξανδρεύς" if mono else "Francisco López Pozo · adaptation",
        url=hes if mono else src,
        description="Γλῶσσαι · Προσθῆκαι χωρισταὶ σημαίνονται."
        if mono
        else "Indicative equivalents aligned via Spanish entries. Approximate Schrevel page links. Includes editorial pairs.",
        attribution=(
            "Greek Wikisource contributors, Γλώσσαι, via dmhruprecht/hesychius. CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/ — regrouped, normalized, supplemented."
            if mono
            else "Adapted from López Pozo, Diccionario Español-Griego-Latín (1997), nikita-moor/latin-dictionary. Page index latin-dict/Schrevel1831. Latin forms from latin-macronizer."
        )
        + " Greek inflections from PhVerkerk/Eulexis_off_line, analyses_gr.txt.",
    )
    keys = sorted(data)
    lat = latforms(keys) if lang == "lat" else {}

    def aliases(k):
        return lat[latin(k)] if lat else set(greek_aliases(k))

    def score(a, k):
        return 10 if a == k else 7 if strip(a) == strip(k) else 0

    path = Path(name + ".zip")
    with zipfile.ZipFile(
        path.with_suffix(".tmp"), "w", compression=8, compresslevel=4
    ) as z:
        z.writestr("index.json", json.dumps(meta, ensure_ascii=False))
        bank = []
        num = 0

        def flush():
            nonlocal num
            if bank:
                num += 1
                z.writestr(
                    f"term_bank_{num}.json",
                    json.dumps(bank, ensure_ascii=False, separators=(",", ":")),
                )
                bank.clear()

        for seq, k in enumerate(keys, 1):
            gloss = render(k, data[k], lang, mono)
            for a in sorted(aliases(k)):
                bank.append([a, "", "", "", score(a, k), gloss, seq, ""])
                if len(bank) == 5000:
                    flush()
        flush()
    tests = (
        {"amāmus": "amo", "puellae": "puella", "hominum": "homo", "uerbum": "verbum"}
        if lat
        else {
            "λόγον": "λόγος",
            "λογον": "λόγος",
            "ἀνθρώπων": "ἄνθρωπος",
            "ανθρωπων": "ἄνθρωπος",
            "ὕδατος": "ὕδωρ",
            "λόγος": "λόγος",
            "ἔρωτος": "ἔρως",
        }
    )
    total = 0
    last = 0
    remaining = set()
    with zipfile.ZipFile(path.with_suffix(".tmp")) as z:
        ic(json.loads(z.read("index.json")))
        for f in z.namelist()[1:]:
            sample = []
            for row in json.loads(z.read(f)):
                a, _, _, _, _, g, seq, _ = row
                if seq != last:
                    if last:
                        assert not remaining, k
                    assert seq == last + 1
                    last = seq
                    k = keys[seq - 1]
                    expected = render(k, data[k], lang, mono)
                    remaining = aliases(k)
                    sample.append(row)
                assert a.strip() and row == [
                    a,
                    "",
                    "",
                    "",
                    score(a, k),
                    expected,
                    seq,
                    "",
                ]
                remaining.remove(a)
                if tests.get(a) == k:
                    del tests[a]
                total += 1
            if sample:
                tc(sample)
    assert not remaining and last == len(keys) and not tests, tests
    path.with_suffix(".tmp").replace(path)
    print(name, len(keys), total, path.stat().st_size, flush=True)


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
        if k and re.search("[α-ωΑ-Ω]", strip(k)) and item["t"].strip():
            d[k].append(item["t"])
    gloss = {k: "Ἡσύχιος · " + "\n".join(dict.fromkeys(v)) for k, v in d.items()}
    for line in (
        (Path(__file__).resolve().parents[2] / "data/lexica/supplement.txt")
        .read_text("utf-8-sig")
        .splitlines()
    ):
        k, t = line.split(" ", 1)
        gloss[k] = "Προσθήκη · " + t + ("\n" + gloss[k] if k in gloss else "")
    make("Hesychius", "Ἡσύχιος · Γλῶσσαι", "grc", "grc", gloss)
