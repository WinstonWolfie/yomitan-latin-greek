"""Write one definition per lemma and native Yomitan deinflection records."""

import json
import zipfile
from pathlib import Path

import fastjsonschema


def validator(name):
    return fastjsonschema.compile(json.loads(Path(name + ".schema").read_text("utf8")))


def write_dictionary(name, metadata, keys, aliases, render):
    metadata.setdefault("revision", "2026.12.23.3")
    metadata.update(format=3, sequenced=True)
    validator("index")(metadata)
    validate = validator("term")
    path = Path(name + ".zip")
    tmp = path.with_suffix(".tmp")
    bank = []
    total = number = 0
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("index.json", json.dumps(metadata, ensure_ascii=False))

        def flush():
            nonlocal total, number
            if not bank:
                return
            validate(bank)
            total += len(bank)
            number += 1
            archive.writestr(
                f"term_bank_{number}.json",
                json.dumps(bank, ensure_ascii=False, separators=(",", ":")),
            )
            bank.clear()

        for seq, lemma in enumerate(sorted(keys), 1):
            bank.append([lemma, "", "", "", 10, render(lemma), seq, ""])
            for form in sorted(set(aliases(lemma)) - {lemma}):
                # An empty rule chain avoids inventing a tense or case for ambiguous forms.
                bank.append([form, "", "", "", 0, [[lemma, []]], -1, ""])
                if len(bank) >= 5000:
                    flush()
            if len(bank) >= 5000:
                flush()
        flush()
    with zipfile.ZipFile(tmp) as archive:
        if archive.testzip() is not None:
            raise ValueError(f"Invalid ZIP: {tmp}")
    tmp.replace(path)
    print(name, len(keys), total, flush=True)
