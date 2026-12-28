import functools
import json
import re
import unicodedata as ud
from collections import defaultdict
from pathlib import Path


def nfc(s):
    return ud.normalize("NFC", s)


def strip(s):
    return "".join(c for c in ud.normalize("NFD", s.lower()) if not ud.combining(c))


def latin(s):
    return strip(s).replace("j", "i").replace("v", "u")


def greek(s):
    return strip(s).replace("ς", "σ")


def save(name, d):
    Path(name).write_text(json.dumps(d, ensure_ascii=False), "utf8")


def read(name):
    return json.loads(Path(name).read_text("utf8"))


def load_h():
    return json.loads(
        Path("lexicon.js").read_text("utf8").split("const LEXICON = ")[1].strip()[:-1]
    )


def hentry(d):
    return nfc(d["h"].strip(" <>*†[]()·.")).lower()


@functools.lru_cache(150000)
def decode(s):
    s = re.sub("[0-9_^*]", "", s.lower())
    if not re.fullmatch(r"[a-z()/=+|\\]+", s):
        return ""
    s = re.sub("^([()/=+|]+)([aehiouwr])", r"\2\1", s)
    s = s.translate(
        str.maketrans(
            "abgdezhqiklmncoprstufxyw()/=+|\\",
            "αβγδεζηθικλμνξοπρστυφχψω\u0314\u0313\u0301\u0342\u0308\u0345\u0300",
        )
    )
    return nfc(s[:-1] + "ς" if s.endswith("σ") else s)


def morphology():
    assert Path("analyses.txt").stat().st_size == 77801672
    lemmas = defaultdict(set)
    table = defaultdict(set)
    evidence = defaultdict(set)
    for line in open("analyses.txt", encoding="utf8"):
        for part in re.split(r"(?<=})\t", line):
            a = decode(part.split("\t")[0])
            if not a or not a.isalpha():
                continue
            for item, analysis in re.findall(r"\{([^\t{}]+)\t([^{}]*)\}", part):
                k = decode(item.split(",")[-1])
                if k and k.isalpha():
                    lemmas[greek(k)].add(k)
                    table[k].add(a)
                    tag = analysis.split(" ")[0]
                    if tag in {"pres", "imperf", "fut", "aor", "perf", "plup"}:
                        evidence[k].add("v")
                    elif tag in {"masc", "fem", "neut"}:
                        evidence[k].add(tag)
    save("categories.json", {k: sorted(v) for k, v in evidence.items()})
    save("lemmas.json", {k: sorted(v) for k, v in lemmas.items()})
    save("forms.json", {k: sorted(v) for k, v in table.items()})
    print(len(table), sum(map(len, table.values())))


if __name__ == "__main__":
    morphology()
