"""Build Yomitan dictionaries in a private working directory."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache"
DIST = ROOT / "dist"
SOURCES = json.loads((ROOT / "sources.json").read_text("utf8"))
OUTPUTS = {
    "Forcellini-Latinum": "la-la",
    "Forcellini-Exempla": "la-la",
    "Forcellini-Translationes": "la-mul",
    "Latino-Graecum": "la-grc",
    "Graeco-Latinum": "grc-la",
    "Hesychius": "grc-grc",
}
COMMON = {"macrons.txt", "words", "index.schema", "term.schema"}
LATIN = {f"{i}.txt" for i in range(2, 7)}
GREEK = set(SOURCES) - COMMON - LATIN


def fetch(name):
    spec = SOURCES[name]
    dest = CACHE / name
    if dest.exists():
        file = dest
    else:
        file = dest.with_suffix(dest.suffix + ".part")
        print("Downloading", name, flush=True)
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "--retry-all-errors",
                "--retry-max-time",
                "600",
                "--connect-timeout",
                "20",
                "--max-time",
                "300",
                spec["url"],
                "-o",
                str(file),
            ],
            check=True,
        )
    if hashlib.sha256(file.read_bytes()).hexdigest() != spec["sha256"]:
        raise ValueError(
            f"Checksum mismatch for {file}. Check the upstream version before continuing."
        )
    if file != dest:
        file.replace(dest)


def run(script, *args):
    print(script, flush=True)
    subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "src" / script), *args],
        cwd=CACHE,
        check=True,
    )


def publish_local(names):
    for name in names:
        dest = DIST / OUTPUTS[name]
        dest.mkdir(parents=True, exist_ok=True)
        (CACHE / (name + ".zip")).replace(dest / (name + ".zip"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target",
        choices=["all", "latin", "greek", "fetch", "test"],
        default="all",
        nargs="?",
    )
    target = parser.parse_args().target
    if target == "test":
        subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tests/examples.py")], check=True
        )
        return
    CACHE.mkdir(exist_ok=True)
    names = (
        COMMON
        | (LATIN if target != "greek" else set())
        | (GREEK if target != "latin" else set())
    )
    if not shutil.which("curl") and any(not (CACHE / n).exists() for n in names):
        parser.error("Install curl to download missing inputs.")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, sorted(names)))
    if target in ("all", "latin"):
        for stage in ["extract", "sections", "figurative", "suite"]:
            run(f"forcellini/{stage}.py")
        publish_local(name for name in OUTPUTS if name.startswith("Forcellini-"))
    if target in ("all", "greek"):
        run("lexica/core.py")
        run("lexica/align.py")
        run("lexica/build.py", "la", "grc", "mono")
        publish_local(name for name in OUTPUTS if not name.startswith("Forcellini-"))


if __name__ == "__main__":
    main()
