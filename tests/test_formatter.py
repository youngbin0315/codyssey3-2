import unittest

from gitgen import formatter, safe_mode


class FormatterTest(unittest.TestCase):
    def test_commit_long_title_is_truncated(self):
        msg, notes = formatter.format_commit("feat: " + "가" * 100 + "\n\n- 내용")
        self.assertLessEqual(len(msg.splitlines()[0]), formatter.COMMIT_TITLE_MAX)
        self.assertTrue(notes)

    def test_pr_missing_sections_are_added(self):
        title, body, notes = formatter.format_pr("TITLE: feat: 테스트\n## Why\n- 이유")
        for s in formatter.PR_SECTIONS:
            self.assertIn(f"## {s}", body)
        self.assertEqual(body.count("\n- "), 3)  # 섹션마다 불릿 1개 이상

    def test_pr_title_limit(self):
        title, _, _ = formatter.format_pr("TITLE: " + "a" * 200 + "\n## Why\n- a\n## What\n- b\n## How to Test\n- c")
        self.assertLessEqual(len(title), formatter.PR_TITLE_MAX)


class SafeModeTest(unittest.TestCase):
    def test_masking(self):
        text, counts = safe_mode.mask_text('key = "sk-abcdefghijklmnop1234" mail a@b.com')
        self.assertNotIn("sk-abcdef", text)
        self.assertNotIn("a@b.com", text)
        self.assertTrue(counts)

    def test_code_identifiers_are_not_masked(self):
        code = 'def f(api_key: str, model: str):\n    api_key = get_api_key()\n    h = {"x-api-key": api_key}'
        text, counts = safe_mode.mask_text(code)
        self.assertEqual(text, code)
        self.assertFalse(counts)

    def test_secret_literals_are_masked(self):
        text, counts = safe_mode.mask_text('password = "hunter2hunter2"\nAPI_KEY=abcdef123456789')
        self.assertNotIn("hunter2", text)
        self.assertNotIn("abcdef123456789", text)

    def test_limits(self):
        diff = "".join(f"diff --git a/f{i}.py b/f{i}.py\n+line\n" for i in range(20))
        out, rep = safe_mode.apply_safe_mode(diff, max_files=3, max_lines=200)
        self.assertEqual(rep["sent_files"], 3)
        self.assertTrue(rep["truncated"])


if __name__ == "__main__":
    unittest.main()