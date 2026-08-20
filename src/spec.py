"""편집 명세 — 무엇을 몇 건 바꿀 것인가.

명세는 JSON이다. 의존성 없이 표준 라이브러리로 읽히고, 사람이 손으로도
쓰지만 대개는 스크립트나 에이전트가 만들어 낸다.

    {
      "newline": "lf",
      "edits": [
        {"file": "a.md", "find": "updated: 2026-08-14",
                         "replace": "updated: 2026-08-20"},
        {"file": "b.md", "find": "32시간", "replace": "28시간", "expect": 2}
      ]
    }

🔴 `expect` 의 기본값은 **1**이다. `>=1` 이 아니다.

0건이 위험한 건 분명하지만 2건도 그만큼 위험하다. 한 곳만 바꾸려고 쓴
치환이 문서 안 열두 곳에 걸리는 사고는 조용히 지나가지 않고 다음 사람이
읽을 때 드러난다. 양쪽 다 기본값으로 막는다.
"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_EXPECT = 1
NEWLINES = {"lf": "\n", "crlf": "\r\n", "keep": None}


class SpecError(ValueError):
    """명세가 성립하지 않는다. 파일은 하나도 안 건드린 상태다."""


class Edit:
    __slots__ = ("file", "find", "replace", "expect", "regex", "index")

    def __init__(self, file, find, replace, expect=DEFAULT_EXPECT,
                 regex=False, index=0):
        self.file, self.find, self.replace = Path(file), find, replace
        self.expect, self.regex, self.index = expect, regex, index

    def __repr__(self):
        return f"Edit#{self.index}({self.file}, expect={self.expect})"


def parse(text: str) -> tuple[list[Edit], str | None]:
    """(편집 목록, 줄바꿈). 하나라도 어긋나면 SpecError."""
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        raise SpecError(f"JSON 이 아니다: {e}") from None

    if not isinstance(raw, dict) or "edits" not in raw:
        raise SpecError("최상위에 `edits` 배열이 있어야 한다")

    nl_key = raw.get("newline", "keep")
    if nl_key not in NEWLINES:
        raise SpecError(f"newline 은 {'/'.join(NEWLINES)} 중 하나다 — 받은 값 {nl_key!r}")

    edits = []
    for i, e in enumerate(raw["edits"]):
        if not isinstance(e, dict):
            raise SpecError(f"{i}번 편집이 객체가 아니다")
        for key in ("file", "find", "replace"):
            if key not in e:
                raise SpecError(f"{i}번 편집에 `{key}` 가 없다")
        expect = e.get("expect", DEFAULT_EXPECT)
        if not isinstance(expect, int) or expect < 0:
            raise SpecError(f"{i}번 편집의 expect 는 0 이상 정수다 — 받은 값 {expect!r}")
        if e["find"] == "":
            raise SpecError(f"{i}번 편집의 find 가 빈 문자열이다")
        edits.append(Edit(e["file"], e["find"], e["replace"],
                          expect, bool(e.get("regex", False)), i))

    if not edits:
        raise SpecError("편집이 0건이다")
    return edits, NEWLINES[nl_key]


def load(path) -> tuple[list[Edit], str | None]:
    p = Path(path)
    if not p.is_file():
        raise SpecError(f"명세 파일이 없다: {p}")
    return parse(p.read_text(encoding="utf-8"))
