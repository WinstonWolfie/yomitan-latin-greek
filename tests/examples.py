"""Check the six local Yomitan ZIPs without network access."""

import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
CASES = {
    "la-la/Forcellini-Latinum": {
        "amāmus": "Amore prosequor",
        "hominum": "Animal rationis",
    },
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
    "grc-grc/Hesychius": {"λόγον": "ὑπόθεσις", "ἔρωτος": "πόθος", "ἀνθρώπων": "ζῷον"},
}


def check(name, count):
    path = DIST / (name + ".zip")
    head = None
    aliases = set()
    wanted = CASES[name]
    hits = set()
    heads = {}
    greek_suite = "grc" in name
    returned = {}
    forms_for_gloss = set()
    homographs = {"ὅρος", "ὄρος", "ὀρός"}
    targets = {k: set() for k in homographs | {"ορος", "ειμι", "εἶμι", "εἰμί"}}

    pairs = set()
    total = 0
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
            rows = json.loads(archive.read(f))
            assert rows, (name, f)
            total += len(rows)
            for form, reading, tags, rules, score, gloss, seq, extra in rows:
                assert form and form.strip() == form and type(score) is int
                assert not (reading or tags or rules or extra)
                assert len(gloss) == 1
                if seq == -1:
                    # Redirects immediately follow their canonical row, even across banks.
                    assert (
                        head is not None
                        and gloss == [[head, []]]
                        and form != head
                        and form not in aliases
                    ), (name, form, head)
                    aliases.add(form)
                else:
                    assert seq == len(heads) + 1 and form not in heads
                    head = form
                    aliases = set()
                    assert gloss[0]["type"] == "structured-content"
                    contents = gloss[0]["content"]
                    definition = contents[0].strip()
                    assert definition and not definition.startswith(head + "\n")
                    heads[head] = definition
                    links = [
                        item["href"]
                        for item in contents
                        if isinstance(item, dict) and item.get("tag") == "a"
                    ]
                    assert links and all(
                        urlsplit(u).scheme == "https" and urlsplit(u).hostname
                        for u in links
                    )
                    if "Forcellini-" in name:
                        assert not re.search("Additament|Excerpta|OCR", str(gloss))
                        assert links == [
                            "https://www.lexica.linguax.com/forc2.php?searchedLG="
                            + head
                        ]
                    if direction in ("la-grc", "grc-la"):
                        for word in definition.split(", "):
                            pairs.add(
                                (head, word) if direction == "la-grc" else (word, head)
                            )
                if greek_suite:
                    # Do not repeat the same gloss for a form via variant lemmas.
                    if seq != -1:
                        forms_for_gloss = returned.setdefault(definition, set())
                    assert form not in forms_for_gloss, (name, form, head)
                    forms_for_gloss.add(form)
                    if form in targets:
                        targets[form].add(head)
                if form in wanted and wanted[form] in definition:
                    hits.add(form)
                if direction.startswith("la-") and form in ("vitae", "mortem"):
                    assert (
                        seq == -1 and head == {"vitae": "vita", "mortem": "mors"}[form]
                    )
                    hits.add(form)
    assert wanted.keys() <= hits, (name, wanted.keys() - hits)
    if direction.startswith("la-"):
        assert {"vitae", "mortem"} <= hits
    if direction.startswith("grc-"):
        assert targets["ορος"] == homographs, targets
        for word in homographs:
            assert targets[word] == {word}, targets
    if direction == "grc-la":
        assert set(heads["ὅρος"].split(", ")) == {"finis", "limes", "terminus"}
        assert heads["ὄρος"] == "mons" and heads["ὀρός"] == "serum lactis"
        assert {"donum", "palmus"} <= set(heads["δῶρον"].split(", "))
        assert {"εἰμί", "εἶμι"} <= targets["ειμι"]
        assert heads["εἰμί"] == "sum" and heads["εἶμι"] == "eo"
    if direction == "grc-grc":
        assert not {"αὐλὰ πανδέκτης", "βάναυσοι τέχναι", "γάδου ἀΐδων"} & heads.keys()
        assert heads["ἀντολαί"] == "γενέσεις"
        assert "(Ar. fr. 102)" in heads["γλίχει"]
        assert "πόθος. ἀγάπη. φιλία" in heads["ἔρως"]
        assert "ὑπόθεσις q" not in heads["λόγος"]
        for head, body in heads.items():
            assert not any(ord(c) < 32 and c != "\n" for c in body), (head, body)
            assert not re.search(r"Προσθήκη ·|Ἡσύχιος ·|†|…|\.{2,}", body), (head, body)
            assert re.search("[α-ωά-ώἀ-῾]", re.sub(r"\([^()]*\)", "", body).lower()), (
                head,
                body,
            )
    if direction == "la-mul":
        for line in (
            (ROOT / "data/forcellini/additions.txt").read_text("utf-8-sig").splitlines()
        ):
            lemma, _, it, fr, en, de, es, gr = line.split("|")
            assert dict(row.split(". ", 1) for row in heads[lemma].splitlines()) == {
                "Hisp": es,
                "Angl": en,
                "It": it,
                "Fr": fr,
                "Germ": de,
                "Gr": gr,
            }
        assert "Angl. life" in heads["vita"] and "Hisp. muerte" in heads["mors"]
    assert len(heads) == count, (name, len(heads), count)
    print("OK", name, len(heads), total, flush=True)
    return pairs


def check_greek_source():
    # Check the parser independently of the editorial overrides.
    sys.path.insert(0, str(ROOT / "src" / "lexica"))
    from cleanup import clean_gloss, match_lemma

    variants = {"οροσ": ["ὅρος", "ὄρος", "ὀρός"]}
    for lemma in variants["οροσ"]:
        assert match_lemma(lemma, variants) == lemma
    assert match_lemma("ορος", variants) is None
    assert match_lemma("`óρος", variants) == "ὅρος"
    assert match_lemma("´óρος", variants) == "ὄρος"
    assert match_lemma("-εος", {"εοσ": ["ἑός"]}) is None
    assert clean_gloss("... (Corinn. fr. 17)") == ""
    assert clean_gloss("πόθος AS. ἀγάπη. φιλία") == "πόθος. ἀγάπη. φιλία"
    assert clean_gloss("ἥλιον (p) †Κρῆτες") == ""
    assert (
        clean_gloss("ὀφθαλμός. r. s ὅρασις (Eur. Med. 187)")
        == "ὀφθαλμός. ὅρασις (Eur. Med. 187)"
    )
    assert clean_gloss("γενέσεις. †λείπει") == "γενέσεις"
    assert clean_gloss("ἐπιθυμεῖς (Ar. fr. 102) q") == "ἐπιθυμεῖς (Ar. fr. 102)"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run tests without Python optimization.")
    check_greek_source()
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
