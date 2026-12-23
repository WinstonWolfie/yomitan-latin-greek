import collections
import unicodedata as ud
from pathlib import Path


def flat(s):
    return (
        ud.normalize("NFD", s.lower().replace("æ", "ae").replace("œ", "oe"))
        .encode("ascii", "ignore")
        .decode()
    )


def norm(s):
    return flat(s).replace("j", "i").replace("v", "u")


heads = {}
for line in Path("words").read_text("utf8").splitlines():
    if " => " not in line:
        continue
    x, y = line.split(" => ", 1)
    y = y.split()[0].strip(".,()[]*")
    k = norm(y)
    if k.isalpha() and len(k) > 1:
        heads.setdefault(k, y)
lex = sorted(heads)
forms = collections.defaultdict(set)
for line in open("macrons.txt", encoding="utf8"):
    a, _, b, *_ = line.split("\t")
    k = norm(b.strip("0123456789"))
    if k in heads:
        forms[a].add(k)
valid = (
    set(forms)
    | set(heads)
    | set(
        "a e o i u et non id qui quae quod ut ab est ad in de ac seu genus idem dicitur significat proprie appellatur apud vide ita saepe etiam translate item hinc".split()
    )
)
