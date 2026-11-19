"""Fetch the raw corpus: top-N PyPI projects from hugovk/top-pypi-packages,
then each project's PyPI JSON. Keeps only plain strings (no parsing with
packaging, so the corpus is independent of the code under test).

Usage: python -I fetch_corpus.py OUT_DIR N
Writes OUT_DIR/top-pypi-packages.json (the dump as fetched) and
OUT_DIR/raw_corpus.json: {project: {versions, requires_dist, requires_python}}.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DUMP_URL = "https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json"


def get(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2**i)
        except Exception:
            time.sleep(2**i)
    return None


def fetch(project: str) -> tuple[str, dict | None]:
    raw = get(f"https://pypi.org/pypi/{project}/json")
    if raw is None:
        return project, None
    d = json.loads(raw)
    info = d.get("info") or {}
    releases = d.get("releases") or {}
    rp = set()
    if info.get("requires_python"):
        rp.add(info["requires_python"])
    for files in releases.values():
        for f in files:
            if f.get("requires_python"):
                rp.add(f["requires_python"])
    return project, {
        "versions": list(releases.keys()),
        "requires_dist": list(info.get("requires_dist") or []),
        "requires_python": sorted(rp),
    }


def main() -> None:
    out = Path(sys.argv[1])
    n = int(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    dump = get(DUMP_URL)
    assert dump is not None
    (out / "top-pypi-packages.json").write_bytes(dump)
    rows = json.loads(dump)["rows"][:n]
    names = [r["project"] for r in rows]
    corpus: dict[str, dict] = {}
    missing = []
    with ThreadPoolExecutor(16) as ex:
        for i, (name, data) in enumerate(ex.map(fetch, names), 1):
            if data is None:
                missing.append(name)
            else:
                corpus[name] = data
            if i % 500 == 0:
                print(i, "fetched", file=sys.stderr)
    (out / "raw_corpus.json").write_text(json.dumps(corpus, sort_keys=True))
    (out / "missing.json").write_text(json.dumps(missing))
    print(f"projects requested={len(names)} fetched={len(corpus)} missing={len(missing)}")


if __name__ == "__main__":
    main()
