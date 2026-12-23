import json
import re
from pathlib import Path

from common import norm, valid

fig = {}
for k, (_, body) in json.loads(Path("bodies.json").read_text("utf8")).items():
    if "Translate" not in body and "Figurate" not in body and "Metaphorice" not in body:
        continue
    s = " ".join(re.sub(r"[-¬] *\n\s*(?=[a-z])", "", body).split())
    s = re.sub(r"\((?:Dativ|Accus|Genit|Ablat)\.\)", "", s)
    for m in re.finditer(
        r"\b(?:Translate|Figurate|Metaphorice)\b[., ]+(?:[fI] [iI]\. )?([a-zA-Z, ]{10,200})[.;]",
        s,
    ):
        t = m[1].strip()
        words = [norm(w.strip(",")) for w in t.split()]
        if (
            len(words) >= 3
            and all(w in valid for w in words)
            and words[-1]
            not in [
                "apud",
                "in",
                "et",
                "ab",
                "ad",
                "cum",
                "pro",
                "ex",
                "de",
                "a",
                "ut",
                "uel",
                "id",
                "est",
                "sic",
            ]
        ):
            fig[k] = "Translate · OCR\n" + t + "."
            break
print("Figurative uses", len(fig))
for line in (
    (Path(__file__).resolve().parents[2] / "data/forcellini/figurative.txt")
    .read_text("utf-8-sig")
    .splitlines()
):
    k, t = line.split(" ", 1)
    fig[norm(k)] = "Translate · Additamentum\n" + t
Path("figurative.json").write_text(json.dumps(fig, ensure_ascii=False), "utf8")
