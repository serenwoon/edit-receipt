"""적용 — 건수 대조와 원자성."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import apply, spec  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def file(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8", newline="")
        return p

    def edit(self, path, find, replace, **kw):
        return spec.Edit(path, find, replace, kw.pop("expect", 1), **kw)


class TestCount(Base):
    def test_한_건을_바꾼다(self):
        p = self.file("a.md", "updated: 2026-08-04\n본문\n")
        res, written = apply.run([self.edit(p, "2026-08-04", "2026-08-20")])
        self.assertTrue(res[0].ok)
        self.assertIn(p, written)
        self.assertIn("2026-08-20", p.read_text(encoding="utf-8"))

    def test_0건이면_막는다(self):
        """2026-08-20 에 실제로 난 사고다. 파일엔 08-04 가 있는데
        08-14 를 찾아 바꾸는 코드를 돌렸다. 아무것도 안 바뀌었고
        아무 에러도 없었다. 며칠 뒤 다른 검사기가 잡을 때까지 몰랐다."""
        p = self.file("a.md", "updated: 2026-08-04\n")
        res, written = apply.run([self.edit(p, "2026-08-14", "2026-08-20")])
        self.assertFalse(res[0].ok)
        self.assertEqual(written, {})
        self.assertIn("못 찾았다", res[0].reason)
        self.assertEqual(p.read_text(encoding="utf-8"), "updated: 2026-08-04\n")

    def test_2건인데_1건을_기대하면_막는다(self):
        """반대 방향의 사고. 한 곳만 고치려던 치환이 열두 곳에 걸린다."""
        p = self.file("a.md", "32시간 ... 실질 32시간")
        res, _ = apply.run([self.edit(p, "32시간", "28시간")])
        self.assertFalse(res[0].ok)
        self.assertIn("2건", res[0].reason)

    def test_expect를_주면_여러_건도_통과한다(self):
        p = self.file("a.md", "32시간 ... 실질 32시간")
        res, written = apply.run([self.edit(p, "32시간", "28시간", expect=2)])
        self.assertTrue(res[0].ok)
        self.assertEqual(p.read_text(encoding="utf-8").count("28시간"), 2)

    def test_expect_0은_없음을_확인한다(self):
        p = self.file("a.md", "깨끗하다")
        res, written = apply.run([self.edit(p, "잔재", "", expect=0)])
        self.assertTrue(res[0].ok)
        self.assertEqual(written, {})

    def test_이미_적용된_것과_못_찾은_것을_가른다(self):
        """둘 다 0건이지만 원인이 다르다. 하나는 다시 돌린 것이고
        하나는 패턴이 틀린 것이다. 영수증이 이걸 구분해야 한다."""
        p = self.file("a.md", "updated: 2026-08-20\n")
        res, _ = apply.run([self.edit(p, "2026-08-04", "2026-08-20")])
        self.assertFalse(res[0].ok)
        self.assertIn("이미 적용", res[0].reason)

    def test_없는_파일은_막는다(self):
        res, written = apply.run([self.edit(self.dir / "없다.md", "x", "y")])
        self.assertFalse(res[0].ok)
        self.assertIn("파일이 없다", res[0].reason)


class TestAtomic(Base):
    def test_하나가_어긋나면_앞의_것도_안_쓴다(self):
        a = self.file("a.md", "바꿀것")
        b = self.file("b.md", "없는것")
        res, written = apply.run([
            self.edit(a, "바꿀것", "바뀜"),
            self.edit(b, "찾을수없음", "무엇"),
        ])
        self.assertTrue(res[0].ok)
        self.assertFalse(res[1].ok)
        self.assertEqual(written, {})
        self.assertEqual(a.read_text(encoding="utf-8"), "바꿀것")

    def test_dry_run_은_통과해도_안_쓴다(self):
        p = self.file("a.md", "바꿀것")
        res, written = apply.run([self.edit(p, "바꿀것", "바뀜")], write=False)
        self.assertTrue(res[0].ok)
        self.assertIn(p, written)
        self.assertEqual(p.read_text(encoding="utf-8"), "바꿀것")

    def test_뒤_편집은_앞_편집의_결과에서_센다(self):
        """원본에서 세면 앞 편집이 만든 문자열을 놓친다."""
        p = self.file("a.md", "하나")
        res, _ = apply.run([
            self.edit(p, "하나", "둘"),
            self.edit(p, "둘", "셋"),
        ])
        self.assertTrue(all(r.ok for r in res))
        self.assertEqual(p.read_text(encoding="utf-8"), "셋")

    def test_같은_파일_편집이_순서대로_쌓인다(self):
        p = self.file("a.md", "A B")
        apply.run([self.edit(p, "A", "1"), self.edit(p, "B", "2")])
        self.assertEqual(p.read_text(encoding="utf-8"), "1 2")


class TestNewline(Base):
    def test_lf로_맞춘다(self):
        p = self.file("a.md", "한\r\n둘\r\n")
        apply.run([self.edit(p, "한", "1")], newline="\n")
        self.assertNotIn(b"\r", p.read_bytes())

    def test_crlf로_맞춘다(self):
        p = self.file("a.md", "한\n둘\n")
        apply.run([self.edit(p, "한", "1")], newline="\r\n")
        self.assertEqual(p.read_bytes().count(b"\r\n"), 2)

    def test_keep은_섞인_채로_둔다(self):
        p = self.file("a.md", "한\r\n둘\n")
        apply.run([self.edit(p, "한", "1")], newline=None)
        self.assertIn(b"\r\n", p.read_bytes())

    def test_줄바꿈만_바뀌어도_쓴다(self):
        """편집 건수는 맞는데 본문이 그대로일 때도 정규화는 남는다."""
        p = self.file("a.md", "한\r\n")
        _, written = apply.run([self.edit(p, "한", "한")], newline="\n")
        self.assertIn(p, written)


class TestRegex(Base):
    def test_정규식은_켜야_돈다(self):
        p = self.file("a.md", "a.c 그리고 abc")
        res, _ = apply.run([self.edit(p, "a.c", "X")])
        self.assertTrue(res[0].ok)
        self.assertEqual(p.read_text(encoding="utf-8"), "X 그리고 abc")

    def test_켜면_정규식으로_센다(self):
        p = self.file("a.md", "a.c 그리고 abc")
        res, _ = apply.run([self.edit(p, "a.c", "X", expect=2, regex=True)])
        self.assertTrue(res[0].ok)

    def test_깨진_정규식은_막는다(self):
        p = self.file("a.md", "본문")
        res, written = apply.run([self.edit(p, "[", "X", regex=True)])
        self.assertFalse(res[0].ok)
        self.assertIn("정규식", res[0].reason)
        self.assertEqual(written, {})
