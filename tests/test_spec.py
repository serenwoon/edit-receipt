"""명세 읽기."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import spec  # noqa: E402


def one(**kw):
    e = {"file": "a.md", "find": "x", "replace": "y"}
    e.update(kw)
    return '{"edits": [%s]}' % __import__("json").dumps(e)


class TestParse(unittest.TestCase):
    def test_최소_명세를_읽는다(self):
        edits, nl = spec.parse(one())
        self.assertEqual(len(edits), 1)
        self.assertIsNone(nl)

    def test_expect_기본값은_1이다(self):
        """`>=1` 이 아니다. 2건 걸리는 것도 사고다."""
        self.assertEqual(spec.parse(one())[0][0].expect, 1)

    def test_expect_0도_받는다(self):
        """없어야 정상인 것을 확인할 때 쓴다."""
        self.assertEqual(spec.parse(one(expect=0))[0][0].expect, 0)

    def test_줄바꿈을_읽는다(self):
        self.assertEqual(spec.parse('{"newline":"lf","edits":[{"file":"a","find":"x","replace":"y"}]}')[1], "\n")
        self.assertEqual(spec.parse('{"newline":"crlf","edits":[{"file":"a","find":"x","replace":"y"}]}')[1], "\r\n")

    def test_정규식은_꺼져_있는_게_기본이다(self):
        self.assertFalse(spec.parse(one())[0][0].regex)


class TestReject(unittest.TestCase):
    def bad(self, text, fragment):
        with self.assertRaises(spec.SpecError) as cm:
            spec.parse(text)
        self.assertIn(fragment, str(cm.exception))

    def test_JSON이_아니면_거절한다(self):
        self.bad("{편집:", "JSON")

    def test_edits가_없으면_거절한다(self):
        self.bad('{"newline":"lf"}', "edits")

    def test_편집이_0건이면_거절한다(self):
        """빈 배치가 조용히 성공하면 아무것도 안 한 것이 성공으로 남는다."""
        self.bad('{"edits": []}', "0건")

    def test_find가_비면_거절한다(self):
        """빈 문자열은 모든 위치에 매치돼 건수가 무의미해진다."""
        self.bad(one(find=""), "빈 문자열")

    def test_expect가_음수면_거절한다(self):
        self.bad(one(expect=-1), "0 이상")

    def test_모르는_줄바꿈은_거절한다(self):
        self.bad('{"newline":"mac","edits":[{"file":"a","find":"x","replace":"y"}]}', "newline")

    def test_필수_키가_빠지면_어느_것인지_말한다(self):
        self.bad('{"edits":[{"file":"a","find":"x"}]}', "replace")
