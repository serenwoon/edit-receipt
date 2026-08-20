"""적용 — 세고, 대조하고, 전부 맞을 때만 쓴다.

핵심은 순서다. **먼저 전부 계산해서 건수를 대조하고, 그 다음에 쓴다.**
중간에 하나가 어긋나면 앞의 것도 안 쓴다. 절반만 적용된 파일 묶음은
아무것도 적용 안 된 것보다 나쁘다 — 무엇이 들어갔는지 알 수 없어서
되돌리는 데 손이 더 간다.

같은 파일에 편집이 여럿이면 **명세에 적힌 순서로 겹쳐 쌓는다.** 두 번째
편집의 건수는 첫 번째가 적용된 뒤의 본문에서 센다. 원본에서 세면 앞
편집이 만든 문자열을 뒤 편집이 잡는 경우를 놓친다.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from pathlib import Path


class Result:
    """편집 한 건의 결과. `ok` 가 False 면 배치 전체가 멈춘다."""

    __slots__ = ("edit", "found", "already", "missing_file", "error")

    def __init__(self, edit, found=0, already=0, missing_file=False, error=None):
        self.edit, self.found, self.already = edit, found, already
        self.missing_file, self.error = missing_file, error

    @property
    def ok(self) -> bool:
        return (not self.missing_file and self.error is None
                and self.found == self.edit.expect)

    @property
    def reason(self) -> str | None:
        """왜 막혔는지 한 줄. 통과했으면 None."""
        if self.missing_file:
            return "파일이 없다"
        if self.error:
            return f"정규식이 안 읽힌다 — {self.error}"
        if self.found == self.edit.expect:
            return None
        if self.found == 0 and self.already:
            return (f"0건 — 그런데 바꿀 문자열이 이미 {self.already}건 있다. "
                    f"이미 적용된 것 같다")
        if self.found == 0:
            return "0건 — 못 찾았다"
        return f"{self.found}건 — {self.edit.expect}건을 기대했다"


def _count(text: str, edit) -> tuple[int, int]:
    """(find 건수, replace 가 이미 있는 건수)."""
    if edit.regex:
        found = len(re.findall(edit.find, text))
    else:
        found = text.count(edit.find)
    already = len(re.findall(re.escape(edit.replace), text)) if edit.replace else 0
    return found, already


def _swap(text: str, edit) -> str:
    if edit.regex:
        return re.sub(edit.find, edit.replace, text)
    return text.replace(edit.find, edit.replace)


def _read(path: Path) -> str:
    """🔴 `newline=""` 이 없으면 안 된다.

    파이썬은 텍스트를 읽을 때 기본으로 `
` 을 `
` 으로 바꾼다. 그러면
    원본이 CRLF 였다는 사실이 읽는 순간 사라지고, `keep` 이 아무것도
    보존하지 못한다. 줄바꿈을 다루겠다는 도구가 줄바꿈을 못 읽고 있었다.
    시험 둘이 이걸 잡았다.
    """
    with path.open(encoding="utf-8", newline="") as f:
        return f.read()


def _normalize(text: str, newline: str | None) -> str:
    if newline is None:
        return text
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", newline)


def run(edits, newline=None, write=True) -> tuple[list[Result], dict]:
    """(결과 목록, 쓸 내용). 하나라도 막히면 아무것도 안 쓴다.

    반환하는 dict 는 `{경로: 새 본문}` 이다. write=False 면 계산만 하고
    디스크는 안 건드린다 — `--dry-run` 이 그것이다.
    """
    staged: OrderedDict[Path, str] = OrderedDict()
    originals: dict[Path, str] = {}
    results = []

    for edit in edits:
        path = edit.file
        if path not in staged:
            if not path.is_file():
                results.append(Result(edit, missing_file=True))
                continue
            raw = _read(path)
            originals[path] = raw
            staged[path] = raw
        try:
            found, already = _count(staged[path], edit)
        except re.error as e:
            results.append(Result(edit, error=str(e)))
            continue
        r = Result(edit, found=found, already=already)
        results.append(r)
        if r.ok:
            staged[path] = _swap(staged[path], edit)

    if not all(r.ok for r in results):
        return results, {}

    out = {}
    for path, text in staged.items():
        final = _normalize(text, newline)
        if final != originals[path]:
            out[path] = final

    if write:
        for path, text in out.items():
            path.write_text(text, encoding="utf-8", newline="")

    return results, out
