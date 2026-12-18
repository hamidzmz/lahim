"""python -m tests.bomgen [--seed N] [--out DIR] [--only F-01,H-02] [--large DIR]"""

from __future__ import annotations

import argparse
from pathlib import Path

from .scenarios import SEED, Generator


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED, help="random seed (default: the committed corpus seed)")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent.parent / "fixtures" / "bom" / "files")
    parser.add_argument("--only", default="", help="comma separated scenario ids")
    parser.add_argument("--large", type=Path, help="also write the over-size files into this directory (not committed)")
    args = parser.parse_args()
    gen = Generator(args.out, args.seed)
    gen.run({s.strip() for s in args.only.split(",") if s.strip()} or None)
    manifest = gen.save_manifest()
    if args.large:
        for path in gen.write_large(args.large):
            print("large:", path)
    print(f"{len(gen.entries)} manifest entries, {sum(1 for e in gen.entries if e['file'])} files, manifest: {manifest}")


main()
