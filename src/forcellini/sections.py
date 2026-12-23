import collections
import json
import re
from functools import lru_cache
from pathlib import Path

from common import forms, heads, norm, valid
from wordfreq import zipf_frequency

bodies = json.loads(Path("bodies.json").read_text("utf8"))
langs = ["it", "fr", "es", "de", "en", "grc"]
labels = ["It.", "Fr.", "Hisp.", "Germ.", "Angl.", "Gr."]
extra = {}
for line in (
    (Path(__file__).resolve().parents[2] / "data/forcellini/additions.txt")
    .read_text("utf-8-sig")
    .splitlines()
):
    a, g, *tr = line.split("|")
    extra[norm(a)] = (g, tr)
quotes = collections.defaultdict(list)
for line in (
    (Path(__file__).resolve().parents[2] / "data/forcellini/citations.txt")
    .read_text("utf-8-sig")
    .splitlines()
):
    keys, ref, q = line.split("|")
    for key in keys.split():
        quotes[norm(key)].append(ref + " — " + q)
markers = re.compile(
    r"(?:^|[ (;:])((?:It|Ital|Fr|Hisp|Uisp|Germ|Gerro|Germn|Ang[iIl1]|Ang))\s*[.,:]\s*"
)


@lru_cache(None)
def known(w, lang):
    return zipf_frequency(w, lang) >= 1.6


def translations(s):
    d = {}
    for match in re.finditer(r"\((?:It|Fr|Hisp|Germ)[.,:].{5,640}?\)", s):
        text = match[0]
        marks = list(markers.finditer(text))
        if len(marks) < 2:
            continue
        for i, m in enumerate(marks):
            j = {"It": 0, "Fr": 1, "Hi": 2, "Ui": 2, "Ge": 3, "An": 4}[m[1][:2]]
            t = text[
                m.end() : marks[i + 1].start() if i + 1 < len(marks) else -1
            ].strip(" ;.,:")
            for part in re.split("[,;]", t):
                part = part.strip(" .")
                words = part.lower().split()
                if (
                    not 1 <= len(words) <= 7
                    or len(part) < 3
                    or not all(w.isalpha() and known(w, langs[j]) for w in words)
                ):
                    continue
                if (
                    words[-1]
                    in "a an the to of de di un une der das die le la il el in und et en da".split()
                ):
                    continue
                if max(map(len, words)) < 3:
                    continue
                d.setdefault(j, []).append(part)
        if len(d) >= 3:
            break
    return (
        [labels[j] + " " + ", ".join(dict.fromkeys(d[j])) for j in sorted(d)]
        if len(d) >= 2
        else []
    )


cite = re.compile(
    r"\b((?:Cic|Liv|Horat|Plaut|Ter|Verg|Virg|Ovid|Ov|Caes|Plin|Senec|Lucret|Catull|Martial|Quintil|Tac|Suet|Colum|Varr|Varro|Sall|Curt|Tibull|Prop|Lucan|Juven|Quint|Cels|Cato|Nep|Stat|Petron|Fest|Gell|Quinctil|Flor|Pers|Sil|Apul|Vitruv|Phaedr|Cicero|Quintilian)\. (?:[A-Z][a-z]{0,10}\. |\d+\. ){0,6}\d+\.) ([A-Z][a-z ,A-Z]{12,220}[.!?;:])"
)


def examples(s, k):
    out = []
    for m in cite.finditer(s):
        words = [norm(w.strip(",")) for w in m[2][:-1].split()]
        if len(words) < 4 or not any(w == k or k in forms.get(w, ()) for w in words):
            continue
        if sum(w in valid for w in words) < len(words) * 0.83:
            continue
        out.append(m[1] + " — " + m[2])
        if len(out) == 4:
            break
    return out


grams = collections.defaultdict(set)
for line in open("macrons.txt", encoding="utf8"):
    a, p, b, *_ = line.split("\t")
    k = norm(b.strip("0123456789"))
    label = {
        "n": "subst.",
        "v": "verb.",
        "a": "adi.",
        "d": "adv.",
        "r": "praep.",
        "c": "coni.",
        "p": "pron.",
        "i": "interi.",
    }.get(p[0])
    if label and norm(a) == k:
        grams[k].add(
            label + (" " + p[6] + "." if p[0] == "n" and p[6] in "mfn" else "")
        )
result = {}
for k in sorted(set(bodies) | set(extra) | set(quotes)):
    score, body = bodies.get(k, (0, ""))
    s = " ".join(re.sub(r"[-¬] *\n\s*(?=[a-z])", "", body).split())
    if re.match(r"^\.[A-Z]{2}", s):
        s = ""
    g = " / ".join(sorted(grams[k]))
    parent = re.search(r"\(([a-z]{3,18})\)", s[:95])
    if parent and norm(parent[1]) in heads and norm(parent[1]) != k:
        g += " (" + parent[1] + ")"
    ref = re.search(r"\bV\. ([A-Z]{3,18})\.", s[:350])
    if ref and norm(ref[1]) in heads and norm(ref[1]) != k:
        g += " · Cf. " + ref[1]
    if k in extra:
        g, t = extra[k]
        tr = ["Additamenta"] + [l + " " + w for l, w in zip(labels, t)]
    else:
        tr = translations(s)
    ex = ["Additamenta"] + quotes[k] if quotes[k] else examples(s, k)
    result[k] = (g.strip(" ·"), ex, tr)
Path("sections.json").write_text(json.dumps(result, ensure_ascii=False), "utf8")
for i in range(3):
    items = [(k, v[i]) for k, v in result.items() if v[i]]
    print(("Grammar", "Quotations", "Translations")[i], len(items))
