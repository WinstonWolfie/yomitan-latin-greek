import json
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote

import fastjsonschema
from common import flat, heads, norm
from prepare import allkeys, data, encode, index, lookup, manual, sections

fig = json.loads(Path("figurative.json").read_text("utf8"))


url = "https://www.lexica.linguax.com/forc2.php?searchedLG="


def schema(n):
    return fastjsonschema.compile(json.loads(Path(n + ".schema").read_text("utf8")))


indexcheck = schema("index")
bankcheck = schema("term")


def content(k, part):
    g, e, t = sections.get(k, ("", [], []))
    if part == 0:
        if k not in data:
            return
        lines = [
            g,
            ("Additamentum" if k in manual else "Excerpta · OCR"),
            data[k],
            fig.get(k, ""),
        ]
    else:
        lines = e if part == 1 else t
        if not lines:
            return
        if lines[0] != "Additamenta":
            lines = ["Excerpta · OCR"] + lines
    title = heads[k]
    return {
        "type": "structured-content",
        "content": [
            "\n".join(x for x in [title, *lines] if x) + "\n",
            {
                "tag": "a",
                "href": url + quote(flat(title)),
                "content": "Forcellinus Electronicus ↗",
            },
        ],
    }


def make(i, name):
    path = "Forcellini-" + name + ".zip"
    meta = dict(
        index,
        title="Forcellini · " + name,
        revision="2026.12.23.2",
        targetLanguage="mul" if i == 2 else "la",
    )
    meta["description"] = (
        [
            "Definitiones et notae grammaticae",
            "Exempla cum locis",
            "Interpretationes variis linguis",
        ][i]
        + ". Excerpta machina lecta, mendis obnoxia. Additamenta recentiora separatim indicantur."
    )
    entries = {}
    for k in sorted(allkeys):
        item = content(k, i)
        if item:
            entries[k] = item
    bank = []
    count = 0
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.json", encode(meta))
        for seq, (k, item) in enumerate(entries.items(), 1):
            for a in sorted(lookup[k]):
                bank.append(
                    [
                        a,
                        "",
                        "",
                        "",
                        int(norm(a) == k) * 10 + int(k in manual),
                        [item],
                        seq,
                        "",
                    ]
                )
                if len(bank) == 5000:
                    count += 1
                    z.writestr(f"term_bank_{count}.json", encode(bank))
                    bank.clear()
        if bank:
            z.writestr(f"term_bank_{count + 1}.json", encode(bank))
    seen = set()
    tests = {
        "amo",
        "amāmus",
        "amavi",
        "puellae",
        "hominum",
        "uita",
        "vita",
        "urbem",
        "bellum",
    }
    total = 0
    keys = list(entries)
    with zipfile.ZipFile(path) as z:
        indexcheck(json.loads(z.read("index.json")))
        for f in z.namelist()[1:]:
            rows = json.loads(z.read(f))
            sample = []
            for row in rows:
                a, reading, tags, rules, score, gloss, seq, extra = row
                k = keys[seq - 1]
                assert (
                    a in lookup[k]
                    and gloss == [entries[k]]
                    and not (reading or tags or rules or extra)
                    and type(score) == int
                )
                if seq not in seen:
                    sample.append(row)
                    seen.add(seq)
                if a in tests and (
                    not a.startswith("am")
                    or gloss[0]["content"][1]["href"] == url + "amo"
                ):
                    tests.discard(a)
            if sample:
                bankcheck(sample)
            total += len(rows)
    assert len(seen) == len(entries)
    assert not tests, tests
    print(
        name,
        len(entries),
        total,
        Path(path).stat().st_size,
        "missing",
        tests,
        flush=True,
    )


for i, name in enumerate(["Latinum", "Exempla", "Translationes"]):
    if len(sys.argv) == 1 or name in sys.argv:
        make(i, name)
