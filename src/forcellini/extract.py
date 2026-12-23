import bisect
import json
import re
from pathlib import Path

from common import heads, lex, norm, valid
from rapidfuzz import fuzz, process


def good(s):
    return norm(s) in valid


def excerpts(body, key):
    body = re.sub(r"[-¬] *\n\s*(?=[a-z])", "", body)
    body = " ".join(body.split())
    body = re.sub(
        r"\([^()]{0,850}\)",
        lambda m: (
            " "
            if re.search(r"\b(?:It|Fr|Germ|Hisp|Angl|Angi|Ita[l]?)\b|;", m[0])
            else m[0]
        ),
        body,
    )
    body = body.replace("æ", "ae").replace("œ", "oe")
    ref = re.match(r"^[.,: ]*[VFP]\.? +([A-ZÀ-Ž]{2,})\b", body)
    if ref and norm(ref[1]) in heads and norm(ref[1]) != key and len(body) < 220:
        return "Vide " + heads[norm(ref[1])] + "."
    results = []
    for t in re.split(r"[.!?;:—()\[\]0-9]|[^\w\s,\-]", body[:22000]):
        seq = []
        for token in t.split() + ["#"]:
            word = token.strip(",")
            if (
                word.isalpha()
                and (good(word) or norm(word) == key)
                and (len(word) > 1 or word.lower() in ["a", "e", "o", "i"])
            ):
                seq.append(token)
                continue
            if seq:
                a = " ".join(seq).strip(",")
                n = len(seq)
                if (
                    len(a) >= 5
                    and (
                        n >= 3
                        or n == 2
                        and len(a) > 9
                        or n == 1
                        and len(a) > 6
                        and a.islower()
                        and body.find(a) < 125
                    )
                    and not a.isupper()
                ):
                    if norm(a) != key and not re.search(
                        r"\b(?:der|die das|the|une|dans|della|che|con|delle|les|des|del|pour|und|dalla|una cosa)\b",
                        a,
                    ):
                        results.append(a)
            seq = []
        if len(results) >= 35:
            break
    return "\n".join(dict.fromkeys(results))


pattern = re.compile(
    r"(?m)^[ *†•'‘(\d.\-]{0,7}([A-ZÀ-Þa-z0-9]{2,26}) *(?=[,.:]| [a-z])"
)
entries = {}
bodies = {}
for vol in range(2, 7):
    s = Path(str(vol) + ".txt").read_text("utf8")
    candidates = []
    for m in pattern.finditer(s):
        raw = m[1]
        if sum(x.isupper() for x in raw) < max(2, len(raw) * 0.6):
            continue
        k = norm(raw.replace("l", "I").replace("1", "I").replace("0", "O"))
        if k in heads or s[m.end()] in ",.":
            candidates.append((m.start(), m.end(), k))
    anchors = [
        (i, k) for i, (_, _, k) in enumerate(candidates) if k in heads and len(k) > 3
    ]
    pos = [i for i, k in anchors]
    for i, (a, b, k) in enumerate(candidates):
        j = bisect.bisect_left(pos, i)
        near = sorted(v for h, v in anchors[max(0, j - 7) : j + 8] if h != i)
        if not near:
            continue
        lo, hi = near[len(near) // 4], near[3 * len(near) // 4]
        if k not in heads or not lo <= k <= hi:
            left, right = bisect.bisect_left(lex, lo), bisect.bisect_right(lex, hi)
            if k not in heads and right - left < 120 and len(k) >= 4:
                hit = process.extractOne(
                    k,
                    lex[left:right],
                    scorer=fuzz.ratio,
                    score_cutoff=75 if len(k) < 6 else 80,
                )
                if hit and hit[1] >= (100 - 100 / len(k) - 0.01 if len(k) < 8 else 80):
                    k = hit[0]
            if k not in heads or (
                not lo <= k <= hi and k[:2] != near[len(near) // 2][:2]
            ):
                continue
        end = candidates[i + 1][0] if i + 1 < len(candidates) else len(s)
        body = s[b:end]
        if len(body) < 6:
            continue
        desc = excerpts(body, k)
        score = (
            3000 * (norm(s[a:b].strip()) == k)
            + (s[b] == ",") * 1000
            + min(900, len(desc))
        )
        if score > bodies.get(k, (-1,))[0]:
            bodies[k] = (score, body)
        if desc and score > entries.get(k, (0,))[0]:
            entries[k] = (score, desc)
    print(vol, len(entries), flush=True)
Path("extract.json").write_text(json.dumps(entries, ensure_ascii=False), "utf8")

Path("bodies.json").write_text(json.dumps(bodies, ensure_ascii=False), "utf8")
