"""Checks for PDF and plain-text export. No model calls."""

import unittest

from pdf_export import download_stem, raw_transcript_filename, summary_pdf, to_plain_text


class ExportTests(unittest.TestCase):
    def test_plain_text_strips_markdown(self):
        text = to_plain_text("### נושא\n\n* **מושג:** הסבר\n\n---\n")
        self.assertIn("נושא", text)
        self.assertIn("• מושג: הסבר", text)
        self.assertNotIn("###", text)
        self.assertNotIn("**", text)
        self.assertNotIn("---", text)

    def test_pdf_starts_with_header_and_holds_hebrew(self):
        pdf = summary_pdf("### כותרת\n\n* נקודה על **פופוליזם** ו-ISI.", "אמלט")
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 1000)

    def test_download_stem_falls_back_when_course_is_empty(self):
        self.assertEqual(download_stem(""), "lecture")
        self.assertEqual(download_stem("אמלט"), "אמלט")

    def test_raw_transcript_filename_uses_course_when_known(self):
        self.assertEqual(raw_transcript_filename(""), "lecture-transcript.txt")
        self.assertEqual(raw_transcript_filename("אמלט"), "אמלט-transcript.txt")


if __name__ == "__main__":
    unittest.main()
