import io
import unittest
from contextlib import redirect_stdout

from textkit import word_count, title_case
from textkit.cli import main


class TextkitTests(unittest.TestCase):
    def test_word_count(self):
        self.assertEqual(word_count("a b  c"), 3)

    def test_title_case(self):
        self.assertEqual(title_case("hello world"), "Hello World")

    def test_cli_count(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["count", "x y"]), 0)
        self.assertEqual(buf.getvalue().strip(), "2")
