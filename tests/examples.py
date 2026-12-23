"""End-to-end tests against the local distribution, without network access."""

import json
import zipfile
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / "dist"
CASES = {
    "la-la/Forcellini-Latinum": {"amāmus": "ĂMO", "hominum": "HŎMO"},
    "la-la/Forcellini-Exempla": {"amamus": "Verg. Ecl. 10.69"},
    "la-mul/Forcellini-Translationes": {"amavi": "φιλεῖν"},
    "la-grc/Latino-Graecum": {
        "amāmus": "φιλέω",
        "puellae": "κόρη",
        "hominum": "ἄνθρωπος",
    },
    "grc-la/Graeco-Latinum": {"λόγον": "verbum", "ανθρωπων": "homo", "ὕδατος": "aqua"},
    "grc-grc/Hesychius": {"λόγον": "Ἡσύχιος", "ἔρωτος": "πόθος", "ἀνθρώπων": "ζῷον"},
}


def check(name, expected):
    path = DIST / (name + ".zip")
    missing = expected.copy()
    with zipfile.ZipFile(path) as archive:
        index = json.loads(archive.read("index.json"))
        direction = index["sourceLanguage"] + "-" + index["targetLanguage"]
        assert direction == path.parent.name and index["format"] == 3, name
        assert archive.testzip() is None, path
        for f in archive.namelist():
            if not f.startswith("term_bank_"):
                continue
            for row in json.loads(archive.read(f)):
                a = row[0]
                if a not in missing:
                    continue
                contents = row[5][0]["content"]
                if missing[a] not in contents[0]:
                    continue
                links = [
                    item["href"]
                    for item in contents
                    if isinstance(item, dict) and item.get("tag") == "a"
                ]
                assert links and all(url.startswith("https://") for url in links)
                if (
                    name.startswith("la-")
                    and "Forcellini-" in name
                    and a.startswith("am")
                ):
                    assert links[0].endswith("?searchedLG=amo")
                del missing[a]
            if not missing:
                break
    assert not missing, (name, missing)
    print("OK", name)


if __name__ == "__main__":
    for name, expected in CASES.items():
        check(name, expected)
