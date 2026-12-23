from pathlib import Path
import unittest

page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")


class Page(unittest.TestCase):
    def test_structure(self):
        self.assertEqual(page.count("<h1>"), 1)

    def test_change(self):
        self.assertIn("<h1>修改完成</h1>", page, "请修改网页主标题")


if __name__ == "__main__":
    unittest.main()
