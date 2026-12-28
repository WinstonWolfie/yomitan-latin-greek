import re
from collections import Counter, defaultdict
from pathlib import Path

from cleanup import GREEK, match_lemma
from core import latin, read, save

lem = read("lemmas.json")
categories = read("categories.json")
english_la = read("lat.ls.json")
english_gr = read("grc.lsj.json")
la = {}
tags = defaultdict(set)
identities = defaultdict(set)
for line in open("macrons.txt", encoding="utf8"):
    form, pos, lemma, *_ = line.split("\t")
    identity = lemma
    lemma = lemma.strip("0123456789")
    if lemma.isascii() and lemma.isalpha() and lemma.islower():
        key = latin(lemma)
        la[key] = lemma
        if latin(form) == key:
            tags[key].add(pos[0])
            identities[key].add(identity)
bad = set(
    "a et o de in al ad cum ex e per pro se que ut aut vel cui qui non si ab sine super ante idem ipse inter te me tu hic is ea id quod enim quo solum quam bene male ita tanto uel es un una el la con por para ser como del en se".split()
)


def latword(s):
    s = latin(s.strip(" .,\t-"))
    if s in la and s not in bad and len(s) > 2:
        return la[s]


def compatible(key, word):
    # Eulexis gives genders rather than noun/adjective tags. Multiple
    # genders suggest an adjective. Abstain from ambiguous analyses.
    pos = tags[latin(key)] & {"n", "v", "a"}
    evidence = categories.get(word, [])
    if not evidence or len(pos) != 1 or len(identities[latin(key)]) != 1:
        return False
    if "v" in evidence:
        return pos == {"v"} and evidence == ["v"]
    return pos == ({"n"} if len(evidence) == 1 else {"a"})


def supported(key, word, crowded=False):
    left = english_la.get(latin(key), ())
    right = english_gr.get(word, ())
    # A large cross product is especially unsafe. Require a match near
    # the beginning of both lexicon entries for many-to-many lists.
    if crowded:
        return set(left[:5]).intersection(right[:5])
    return set(left).intersection(right)


def clauses(lines):
    for line in lines:
        if re.match(r"^\*[^ *]+\*", line):
            yield line.split("*")[-1], "main"
        elif line.startswith(">") and line.count(":") == 1:
            # A subentry has its own Spanish qualifier and translations.
            yield line.split(":", 1)[1], "secondary"


pairs = defaultdict(Counter)
audit = Counter()
records = []

for line, source in clauses(open("dict.txt", encoding="utf8")):
    line = re.sub(r"\([^()]*\)", " ", line).strip()
    pending = []
    for part in line.split(";"):
        if ":" in part:
            if pending or part.strip()[0] != ":":
                break
            part = part.split(":", 1)[1]
        m = re.search(r"(?<!\S)([a-zA-Z]{2,}(?:, *[a-zA-Z]+)*)[., ]*$", part.strip())
        prefix = part.strip()[: m.start()] if m else part
        # A multiword Latin predicate cannot be translated by its final token.
        if re.search(r"(?:^|\s)[a-zA-Z]{3,}\s*$", prefix) and m:
            pending = []
            continue
        for i, sub in enumerate(prefix.split(",")):
            if sub.strip().startswith("-") or (i and len(sub.strip()) < 6):
                continue
            word = match_lemma(sub, lem)
            if word and word not in [
                "οὗ",
                "οἱ",
                "εἰς",
                "ἐπί",
                "ἀπό",
                "διά",
                "καί",
                "μέν",
                "ἔχωμαι",
                "ὅδε",
                "τις",
                "τινά",
                "τός",
                "εἷς",
                "ἕως",
                "ἄν",
                "ἄρα",
                "ἀλλά",
                "οἷος",
                "ἄλλος",
                "οὐδέ",
                "οὖν",
                "ὑπό",
                "πρός",
                "κατά",
                "περί",
            ]:
                pending.append(word)
        if m and m[1] not in ("ou", "ov", "os", "on"):
            for l in m[1].split(","):
                key = latword(l)
                if key and len(pending) <= 32:
                    for w in dict.fromkeys(pending):
                        status = source
                        if not compatible(key, w):
                            status = "grammar"
                        elif not supported(key, w, "," in m[1] and len(pending) > 1):
                            status = "sense"
                        else:
                            pairs[key][w] += 1
                        audit[status] += 1
                        records.append([key, w, source, status])
            pending = []
        elif re.search("[a-z]{3,}", prefix) and not GREEK.search(prefix):
            pending = []

print("Candidate occurrences:", audit)
save("alignment-audit.json", records)
manual = {}
for line in (
    (Path(__file__).resolve().parents[2] / "data/lexica/core.tsv")
    .read_text("utf-8-sig")
    .splitlines()
):
    a, translations = line.split("\t")
    words = translations.split()
    manual[a] = words
fixed = {w for group in manual.values() for w in group}
replace = {latin(a) for a in manual}
out = {
    a: [w for w, n in v.most_common() if w not in fixed]
    for a, v in pairs.items()
    if latin(a) not in replace
}
out.update(manual)
# Latin-only replacements preserve the Greek word's other Latin senses.
revisions = Path(__file__).resolve().parents[2] / "data/lexica/latin.tsv"
for line in revisions.read_text("utf-8-sig").splitlines():
    head, translations = line.split("\t")
    alias = la.get(latin(head))
    if alias and alias != head and alias not in manual:
        out.pop(alias, None)
    out[head] = translations.split()
# Corrections are separate from the core list so individual Greek senses
# can be corrected without erasing other translations of the Latin word.
corrections = Path(__file__).resolve().parents[2] / "data/lexica/senses.tsv"
for line in corrections.read_text("utf-8-sig").splitlines():
    word, *targets = line.split("\t")
    for group in out.values():
        if word in group:
            group.remove(word)
    for target in targets:
        out.setdefault(target, []).insert(0, word)
out = {a: v for a, v in out.items() if v}
save("pairs.json", out)
print(len(out), sum(map(len, out.values())))
