import re
from collections import Counter, defaultdict
from pathlib import Path

from cleanup import GREEK, match_lemma
from core import latin, read, save, strip

lem = read("lemmas.json")
la = {}
for line in open("macrons.txt", encoding="utf8"):
    a, p, b, *_ = line.split("\t")
    b = b.lower().strip("0123456789")
    if b.isascii() and b.isalpha():
        la[latin(b)] = b
for line in open("words", encoding="utf8"):
    if " => " in line:
        t = strip(line.split(" => ")[1].split()[0])
        if t.isalpha():
            la.setdefault(latin(t), t)
bad = set(
    "a et o de in al ad cum ex e per pro se que ut aut vel cui qui non si ab sine super ante idem ipse inter te me tu hic is ea id quod enim quo solum quam bene male ita tanto uel es un una el la con por para ser como del en se".split()
)


def latword(s):
    s = latin(s.strip(" .,\t-"))
    if s in la and s not in bad and len(s) > 2:
        return la[s]


pairs = defaultdict(Counter)
for line in open("dict.txt", encoding="utf8"):
    if not re.match(r"^\*[^ *]+\*", line):
        continue
    line = re.sub(r"\([^()]*\)", " ", line.split("*")[-1]).strip()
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
                        pairs[key][w] += 1
            pending = []
        elif re.search("[a-z]{3,}", prefix) and not GREEK.search(prefix):
            pending = []

manual = {}
for line in (
    (Path(__file__).resolve().parents[2] / "data/lexica/core.tsv")
    .read_text("utf-8-sig")
    .splitlines()
):
    a, *words = line.split()
    manual[a] = words
fixed = {w for group in manual.values() for w in group}
replace = {latin(a) for a in manual}
out = {
    a: [w for w, n in v.most_common() if w not in fixed]
    for a, v in pairs.items()
    if latin(a) not in replace
}
out.update(manual)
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
