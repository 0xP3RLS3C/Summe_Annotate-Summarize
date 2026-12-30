"""Checks that do not call the model."""

import unittest

from pipeline import LectureResult, build_clean_input, build_summary_input, to_markdown, validate_api_key


class PipelineTests(unittest.TestCase):
    def test_clean_input_includes_course_terms_and_transcript(self):
        text = build_clean_input("שומעים אותי? נושא: גרדיאנט", "חשבון", "gradient")
        self.assertIn("חשבון", text)
        self.assertIn("gradient", text)
        self.assertIn("שומעים אותי?", text)

    def test_summary_input_uses_cleaned_text_only(self):
        text = build_summary_input("פסקה נקייה על גרדיאנט", "חשבון")
        self.assertIn("פסקה נקייה", text)
        self.assertNotIn("שומעים", text)

    def test_markdown_contains_both_stages(self):
        md = to_markdown(LectureResult(cleaned="נקי", summary="סיכום"), "חשבון")
        self.assertIn("סיכום", md)
        self.assertIn("נקי", md)
        self.assertIn("חשבון", md)

    def test_empty_api_key_is_rejected_before_a_network_call(self):
        with self.assertRaises(RuntimeError):
            validate_api_key("   ")


if __name__ == "__main__":
    unittest.main()
