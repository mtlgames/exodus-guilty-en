"""The same Japanese page must read the same in English: list the pages that don't.

Usage (repo root): python -X utf8 tools/consistency.py [--min 12] [--tsv FILE]
A page is the text between two \\c, with its speaker. --min is the shortest Japanese text (without codes) to report.
Deliberate differences go in docs/consistency-ok.tsv: the Japanese page, then the reason.
"""
import argparse
import collections
import pathlib
import re
import sys

import batches

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALLOWED = ROOT / "docs/consistency-ok.tsv"
CODES = re.compile(r"\\(?:b[01]|w\d\d|[sh])")


def pages(text):
    return [CODES.sub("", p).strip(" ") for p in text.split("\\c")]


def groups(minimum):
    allowed = {line.split("\t")[0] for line in ALLOWED.read_text(encoding="utf-8").splitlines()} if ALLOWED.exists() else set()
    found = collections.defaultdict(lambda: collections.defaultdict(list))
    for _, _, entries in batches.docs():
        for e in entries:
            if e.get("box") not in ("dialogue", "book") or not e.get("en"):
                continue
            jp, en = pages(e["jp"]), pages(e["en"])
            if len(jp) == len(en):
                for n, (j, t) in enumerate(zip(jp, en), 1):
                    if len(re.sub(r"【.*?】|[‥。！？、「」（）\s]", "", j)) >= minimum and j not in allowed:
                        found[j][t].append(f"{batches.entry_key(e)}:{n}")
    return {j: dict(v) for j, v in found.items() if len(v) > 1}


def unify(result, path):
    """Rows for `batches.py fix`: every version takes the first one's page. Read them before applying."""
    entries = {batches.entry_key(e): e for _, _, es in batches.docs() for e in es}
    new = {}
    for versions in result.values():
        spots = [s.rsplit(":", 1) for ids in versions.values() for s in ids]
        key, n = spots[0][0], int(spots[0][1]) - 1
        source, english = entries[key]["jp"].split("\\c")[n], (new.get(key) or entries[key]["en"]).split("\\c")[n]
        for key, n in spots[1:]:
            parts = (new.get(key) or entries[key]["en"]).split("\\c")
            if entries[key]["jp"].split("\\c")[int(n) - 1] == source and parts[int(n) - 1] != english:
                parts[int(n) - 1] = english
                new[key] = "\\c".join(parts)
    pathlib.Path(path).write_text("".join(f"{k}\t{v}\n" for k, v in new.items()), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--min", type=int, default=12)
    parser.add_argument("--tsv")
    parser.add_argument("--unify", metavar="FIX.tsv", help="write rows that give every version the first one's wording")
    args = parser.parse_args()
    result = groups(args.min)
    if args.unify:
        unify(result, args.unify)
    lines = []
    for jp, versions in result.items():
        lines.append(jp)
        lines += [f"\t{en}\t{' '.join(ids)}" for en, ids in versions.items()]
    if args.tsv:
        pathlib.Path(args.tsv).write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        print("\n".join(lines))
    print(f"{len(result)} Japanese pages with more than one English version")
    return 1 if result else 0


if __name__ == "__main__":
    sys.exit(main())
