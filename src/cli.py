"""터미널 출력 — 윈도우 콘솔이 UTF-8 을 안 뱉는 문제만 처리한다."""

from __future__ import annotations

import sys


def utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
