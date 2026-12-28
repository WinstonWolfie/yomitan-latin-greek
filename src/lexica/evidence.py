"""Cross-check candidate senses against Perseus LSJ and Lewis & Short."""

import json
import re
from collections import defaultdict
from pathlib import Path

from core import decode, latin, save

SKIP = set(
    """
and etc esp lit fig also prop with transf one the for absol adj adv subst gen fin
init med dat acc abl nom inf sup sing plur partim comp act pass perf neut masc fem
pres abstr concr metaph partic freq poet opp usu imper fut imperf advb constr
from off into through out away over back down under upon about after before
""".split()
)


# Match complete short glosses, never isolated words from a longer phrase.
def glosses(entry, greek):
    pattern = r"<tr\b[^>]*>([^<]+)</tr>" if greek else r'<hi rend="ital">([^<]+)</hi>'
    for text in re.findall(pattern, entry):
        for phrase in re.split("[,;]", text):
            phrase = " ".join(phrase.lower().strip(" .:").split())
            phrase = re.sub(r"^(?:an?|the|to) ", "", phrase)
            if (
                re.fullmatch("[a-z]+(?: [a-z]+){0,3}", phrase)
                and len(phrase) >= 3
                and phrase not in SKIP
            ):
                yield phrase


def index(prefix, greek):
    result = defaultdict(dict)
    # Only read pinned files even if the cache also holds older editions.
    sources = Path(__file__).resolve().parents[2] / "sources.json"
    for name in sorted(json.loads(sources.read_text("utf8"))):
        if not name.startswith(prefix):
            continue
        path = Path(name)
        for entry in path.read_text("utf8").split("<entryFree ")[1:]:
            header, _, body = entry.partition(">")
            key = re.search(r'\bkey="([^"]+)"', header)
            if not key or key[1].startswith("*") or key[1][0].isupper():
                continue
            lemma = decode(key[1]) if greek else latin(key[1].rstrip("0123456789"))
            if lemma:
                for gloss in glosses(body.partition("</entryFree>")[0], greek):
                    result[lemma].setdefault(gloss, None)
    return {k: list(v)[:12] for k, v in result.items() if v}


if __name__ == "__main__":
    for prefix, greek in [("grc.lsj.", True), ("lat.ls.", False)]:
        result = index(prefix + "perseus-eng", greek)
        print(prefix, len(result), flush=True)
        save(prefix + "json", result)
