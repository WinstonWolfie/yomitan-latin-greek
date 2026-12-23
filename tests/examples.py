"""Check the six local Yomitan ZIPs without network access."""

import json
import re
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
CASES = {
    "la-la/Forcellini-Latinum": {"amāmus": "ĂMO", "hominum": "HŎMO"},
    "la-la/Forcellini-Exempla": {"amamus": "Verg. Ecl. 10.69"},
    "la-mul/Forcellini-Translationes": {"amavi": "φιλεῖν"},
    "la-grc/Latino-Graecum": {
        "amāmus": "φιλέω",
        "puellae": "κόρη",
        "hominum": "ἄνθρωπος",
    },
    "grc-la/Graeco-Latinum": {
        "λόγον": "verbum",
        "λογον": "verbum",
        "ανθρωπων": "homo",
        "ὕδατος": "aqua",
    },
    "grc-grc/Hesychius": {"λόγον": "Ἡσύχιος", "ἔρωτος": "πόθος", "ἀνθρώπων": "ζῷον"},
}


def check(name, count):
    path = DIST / (name + ".zip")
    missing = CASES[name].copy()
    heads = {}
    pairs = set()
    last = total = 0
    with zipfile.ZipFile(path) as archive:
        index = json.loads(archive.read("index.json"))
        direction = index["sourceLanguage"] + "-" + index["targetLanguage"]
        assert direction == path.parent.name and index["format"] == 3, name
        assert index["sequenced"] is True
        files = archive.namelist()
        assert files == [
            "index.json",
            *(f"term_bank_{i}.json" for i in range(1, len(files))),
        ], name
        for f in files[1:]:
            # Reading each member to the end also checks its ZIP CRC.
            rows = json.loads(archive.read(f))
            assert rows, (name, f)
            total += len(rows)
            for form, reading, tags, rules, score, gloss, seq, extra in rows:
                assert form and form.strip() == form and type(score) is int
                assert not (reading or tags or rules or extra)
                if seq != last:
                    assert seq == last + 1, (name, f, seq)
                    last = seq
                    aliases = set()
                    assert len(gloss) == 1 and gloss[0]["type"] == "structured-content"
                    contents = gloss[0]["content"]
                    head, definition = contents[0].strip().split("\n", 1)
                    assert head and definition.strip() and head not in heads, (
                        name,
                        head,
                    )
                    heads[head] = seq
                    canonical = gloss
                    links = [
                        item["href"]
                        for item in contents
                        if isinstance(item, dict) and item["tag"] == "a"
                    ]
                    assert links and all(
                        urlsplit(url).scheme == "https" and urlsplit(url).hostname
                        for url in links
                    ), (name, head)
                    if direction in ("la-grc", "grc-la"):
                        for word in definition.split(", "):
                            pairs.add(
                                (head, word) if direction == "la-grc" else (word, head)
                            )
                assert canonical == gloss and form not in aliases, (name, seq, form)
                aliases.add(form)
                if form in missing and missing[form] in contents[0]:
                    if "Forcellini-" in name and form.startswith("am"):
                        assert (
                            links[0]
                            == "https://www.lexica.linguax.com/forc2.php?searchedLG=amo"
                        )
                    del missing[form]
    assert not missing, (name, missing)
    assert len(heads) == count, (name, len(heads), count)
    print("OK", name, len(heads), total, flush=True)
    return pairs


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run tests without Python optimization.")
    readme = (ROOT / "README.md").read_text("utf8")
    counts = {
        name: int(n.replace(",", ""))
        for name, n in re.findall(r"\| `([^`]+)\.zip` \| [^|]+ \| ([\d,]+) \|", readme)
    }
    assert counts.keys() == CASES.keys(), (
        "README dictionary list differs from the test cases"
    )
    results = {name: check(name, counts[name]) for name in CASES}
    forward = results["la-grc/Latino-Graecum"]
    assert forward and forward == results["grc-la/Graeco-Latinum"]
    print("OK", len(forward), "reciprocal bilingual pairs")
