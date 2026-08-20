"""순진한 쪽 — 오늘 실제로 돌린 코드와 같은 모양이다."""

import pathlib

p = pathlib.Path("examples/silent-no-op/note.md")
t = p.read_text(encoding="utf-8")

t = t.replace("updated: 2026-08-14", "updated: 2026-08-20", 1)   # 0건 매치

p.write_text(t, encoding="utf-8", newline="\n")
print("날짜를 갱신했습니다.")          # ← 아무것도 안 바뀌었는데 이렇게 끝난다
