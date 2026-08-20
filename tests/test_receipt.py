"""영수증 출력."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import apply, receipt, spec  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class TestRender(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def file(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8", newline="")
        return p

    def test_시킨_건수와_바뀐_건수를_나란히_적는다(self):
        p = self.file("a.md", "하나 하나")
        res, w = apply.run([spec.Edit(p, "하나", "둘", 2)])
        out = receipt.render(res, w)
        self.assertIn("시킴", out)
        self.assertIn("바뀜", out)

    def test_막히면_아무것도_안_썼다고_말한다(self):
        p = self.file("a.md", "본문")
        res, w = apply.run([spec.Edit(p, "없음", "x", 1)])
        out = receipt.render(res, w)
        self.assertIn("아무 파일도 안 썼다", out)

    def test_막히면_찾던_문자열을_보여준다(self):
        """무엇을 못 찾았는지 안 보이면 고칠 수가 없다."""
        p = self.file("a.md", "본문")
        res, w = apply.run([spec.Edit(p, "찾던문자열", "x", 1)])
        self.assertIn("찾던문자열", receipt.render(res, w))

    def test_통과했는데_바뀐_파일이_0개면_말한다(self):
        """건수가 맞는 것과 본문이 달라진 것은 다른 얘기다."""
        p = self.file("a.md", "같음")
        res, w = apply.run([spec.Edit(p, "같음", "같음", 1)])
        out = receipt.render(res, w)
        self.assertIn("바뀐 파일이 없다", out)

    def test_긴_경로를_잘라도_끝이_남는다(self):
        p = self.file("a.md", "x")
        long = spec.Edit(Path("a/" * 40 + "a.md"), "x", "y", 1)
        res, w = apply.run([long])
        self.assertIn("a.md", receipt.render(res, w))


class TestCommand(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, spec_text, *args):
        (self.dir / "spec.json").write_text(spec_text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-m", "src", str(self.dir / "spec.json"), *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8")

    def test_통과하면_0으로_끝난다(self):
        p = self.dir / "a.md"
        p.write_text("하나", encoding="utf-8")
        r = self.run_cli('{"edits":[{"file":%s,"find":"하나","replace":"둘"}]}'
                         % __import__("json").dumps(str(p)))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_막히면_1로_끝난다(self):
        """CI 에서 쓰려면 종료 코드가 갈려야 한다."""
        p = self.dir / "a.md"
        p.write_text("하나", encoding="utf-8")
        r = self.run_cli('{"edits":[{"file":%s,"find":"없음","replace":"둘"}]}'
                         % __import__("json").dumps(str(p)))
        self.assertEqual(r.returncode, 1)

    def test_명세가_깨지면_이유를_말하고_끝난다(self):
        r = self.run_cli("{망가진")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("명세를 못 읽었다", r.stdout + r.stderr)

    def test_dry_run_은_파일을_안_건드린다(self):
        p = self.dir / "a.md"
        p.write_text("하나", encoding="utf-8")
        self.run_cli('{"edits":[{"file":%s,"find":"하나","replace":"둘"}]}'
                     % __import__("json").dumps(str(p)), "--dry-run")
        self.assertEqual(p.read_text(encoding="utf-8"), "하나")
