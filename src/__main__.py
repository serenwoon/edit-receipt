"""python -m src <명세.json>

명세대로 바꾸고 영수증을 뱉는다. 하나라도 건수가 어긋나면 아무것도 안 쓴다.
"""

from __future__ import annotations

import argparse
import sys

from . import apply, cli, receipt, spec


def main() -> None:
    cli.utf8_output()
    ap = argparse.ArgumentParser(
        prog="edit-receipt",
        description="일괄 편집에 영수증을 붙인다 — 시킨 건수와 바뀐 건수를 대조한다",
        epilog="건수가 어긋나면 아무 파일도 안 쓴다. 그게 이 도구의 전부다.",
    )
    ap.add_argument("spec", help="편집 명세 JSON")
    ap.add_argument("--dry-run", action="store_true",
                    help="계산만 하고 파일은 안 건드린다")
    args = ap.parse_args()

    try:
        edits, newline = spec.load(args.spec)
    except spec.SpecError as e:
        raise SystemExit(f"명세를 못 읽었다: {e}")

    results, written = apply.run(edits, newline, write=not args.dry_run)
    print(receipt.render(results, written, dry_run=args.dry_run))
    sys.exit(0 if all(r.ok for r in results) else 1)


if __name__ == "__main__":
    main()
