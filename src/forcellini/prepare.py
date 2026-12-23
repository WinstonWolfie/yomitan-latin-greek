import collections
import json
import re
import unicodedata as ud
from pathlib import Path

from common import flat, forms, heads, norm

entries = json.loads(Path("extract.json").read_text("utf8"))
manual = {}
for line in (
    (Path(__file__).resolve().parents[2] / "data/forcellini/glosses.txt")
    .read_text("utf-8-sig")
    .splitlines()
):
    a, b = line.split(" ", 1)
    heads.setdefault(norm(a), a.upper())
    manual[norm(a)] = b


def select(k):
    if k in manual:
        return manual[k]
    score, lines = entries[k]
    best = []
    for i, t in enumerate(lines.splitlines()):
        if t.startswith("Vide "):
            return t
        t = re.sub(
            r"(?i)(?:,?\s+(?:ad|et|ac|in|a|ab|de|e|ex|apud|vel|pro|cum|ut|aut|qui|quod|seu|per|atque|sed|quam|sive|non|est|quae|cuius|cujus))+$",
            "",
            t,
        ).strip(", ")
        if len(t) < 6 or norm(t) == k or len(t) > 275:
            continue
        if re.search(
            r"^(?:as,|is,|ae,|a,|us,|um,|apud |[A-Z] |legitur apud)|\b(?:Cic|Liv|Plin|ibid|Horat|Virg|Ovid|init|fin|supra|infra|apud|etc)\b",
            t,
        ):
            continue
        n = len(t.split())
        if n < 2 and (i > 1 or len(t) < 7 or not t.islower()):
            continue
        rank = (
            min(n, 10)
            - i * 0.75
            + 12
            * bool(
                re.search(
                    r"(?i)^(?:qui |quae |quod |idem |proprie |est |genus |dicitur |qua |quo )",
                    t,
                )
            )
            + 18
            * bool(
                re.search(r"\b" + k + r" (est|dicitur|significat|appellatur) ", norm(t))
            )
            + 4 * (" est " in t)
        )
        best.append((rank, t))
    best.sort(reverse=True)
    return "\n".join("… " + t + " …" for r, t in best[:5] if r >= 0)


data = {k: t for k in sorted(set(entries) | set(manual)) if (t := select(k))}
index = dict(
    title="Forcellini · Excerpta Latina",
    revision="2026.12.23.1",
    format=3,
    sequenced=True,
    sourceLanguage="la",
    targetLanguage="la",
    author="Aegidius Forcellini et al.",
    url="https://archive.org/details/forcellini2",
    description="Excerpta selecta ex Lexico totius Latinitatis. Textus machina lectus, mendis obnoxius. Breves explicationes recentiores additae sunt.",
    attribution="Forcellini, Furlanetto, Corradini, Perin. Internet Archive, volumina I–IV. Lemmata ex nkprasad12/forcellini-words. Formae ex latin-macronizer.",
)


def encode(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


sections = json.loads(Path("sections.json").read_text("utf8"))
allkeys = set(data) | {k for k, (g, e, t) in sections.items() if e or t}
lookup = collections.defaultdict(set)
for k in allkeys:
    lookup[k].update([k, flat(heads[k]), flat(heads[k]).replace("j", "i")])
for form, keys in forms.items():
    if form.isascii() and form.isalpha():
        for k in keys:
            if k in allkeys:
                lookup[k].add(form)
for line in open("macrons.txt", encoding="utf8"):
    a, _, b, m, *_ = line.rstrip().split("\t")
    k = norm(b.strip("0123456789"))
    if k not in allkeys or a not in lookup[k]:
        continue
    marked = ud.normalize("NFC", m.lower().replace("^", "").replace("_", "\u0304"))
    if marked.isalpha() and flat(marked) == a:
        lookup[k].add(marked)
