"""Small wording fixes in script/*.json: replace a phrase inside an entry's English, through batches.py's checks.

Usage (repo root): python -X utf8 tools/repl.py FIXES.tsv [--dry]
FIXES.tsv: id<TAB>old<TAB>new. old must occur exactly once in the entry (id "*" = every entry that has it, any count).
The result goes through `batches.py fix`, so a line that breaks a rule is refused.
"""
import pathlib
import subprocess
import sys

import batches

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main(argv):
    path = pathlib.Path(argv[0])
    entries = {batches.entry_key(e): e for _, _, es in batches.docs() for e in es}
    new, bad = {}, []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        cells = line.split("\t")
        if len(cells) != 3:
            bad.append(f"line {number}: {len(cells)} columns, not 3")
            continue
        key, old, text = cells
        keys = [k for k, e in entries.items() if old in (new.get(k) or e.get("en") or "")] if key == "*" else [key]
        if not keys:
            bad.append(f"line {number}: nothing has {old!r}")
        for k in keys:
            if k not in entries:
                bad.append(f"line {number}: no entry {k}")
                continue
            en = new.get(k, entries[k].get("en") or "")
            if key != "*" and en.count(old) != 1:
                bad.append(f"line {number}: {k} has {old!r} {en.count(old)} times")
                continue
            new[k] = en.replace(old, text)
    if bad:
        print("\n".join(bad))
        return 1
    out = path.with_suffix(".fix.tsv")
    out.write_text("".join(f"{k}\t{en}\n" for k, en in new.items()), encoding="utf-8", newline="\n")
    print(f"{len(new)} entries", flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", str(out), "--since", "none",
                           *argv[1:]], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
