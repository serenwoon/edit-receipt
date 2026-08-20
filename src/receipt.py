"""영수증 — 몇 건을 시켰고 몇 건이 실제로 바뀌었는지.

영수증이라 부르는 이유는 **대조하라고 주는 종이**라서다. 편집기가
"성공했습니다"라고 말하는 건 대조가 아니다. 시킨 건수와 바뀐 건수를
나란히 놓아야 대조가 된다.

바뀐 게 없는 파일도 적는다. 편집은 통과했는데 본문이 그대로인 경우가
있다 — 바꿀 문자열이 원래 값과 같을 때다. 그 줄이 안 보이면 "고쳤다"고
믿게 된다.
"""

from __future__ import annotations


def render(results, written, dry_run=False) -> str:
    lines = []
    passed = all(r.ok for r in results)

    width = max((len(str(r.edit.file)) for r in results), default=10)
    width = min(max(width, 12), 44)

    lines.append(f"  {'파일':<{width}} {'시킴':>4} {'바뀜':>4}  ")
    lines.append(f"  {'-' * (width + 12)}")
    for r in results:
        name = str(r.edit.file)
        if len(name) > width:
            name = "…" + name[-(width - 1):]
        mark = "  " if r.ok else "❌"
        got = "—" if (r.missing_file or r.error) else str(r.found)
        lines.append(f"  {name:<{width}} {r.edit.expect:>4} {got:>4}  {mark}")
        if not r.ok:
            lines.append(f"  {'':<{width}} └ {r.reason}")
            lines.append(f"  {'':<{width}}   찾던 것: {_clip(r.edit.find)}")

    lines.append("")
    if not passed:
        n = sum(1 for r in results if not r.ok)
        lines.append(f"  ❌ {n}건이 어긋나 **아무 파일도 안 썼다.**")
        lines.append("     절반만 적용된 묶음은 되돌리기가 더 어렵다.")
        return "\n".join(lines)

    verb = "쓸 것" if dry_run else "썼다"
    if written:
        lines.append(f"  ✅ {len(results)}건 전부 맞다. 파일 {len(written)}개를 {verb}.")
        for p in written:
            lines.append(f"     {p}")
    else:
        lines.append(f"  ✅ {len(results)}건 전부 맞다. 그런데 **바뀐 파일이 없다** —")
        lines.append("     바꿀 문자열이 원래 값과 같다. 편집이 통과한 것과")
        lines.append("     본문이 달라진 것은 다른 얘기다.")

    unchanged = [r for r in results if r.ok and r.edit.find == r.edit.replace]
    if unchanged:
        lines.append(f"  ⚠️ find 와 replace 가 같은 편집 {len(unchanged)}건.")
    return "\n".join(lines)


def _clip(s, n=48):
    s = s.replace("\n", "⏎")
    return s if len(s) <= n else s[:n] + "…"
