"""Background clean/summarize jobs. No live model calls."""

import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from jobs import is_running, reset_for_tests, snapshot, start_pipeline_job
from library import create_project, get_lecture, save_lecture


class JobTests(unittest.TestCase):
    def setUp(self):
        reset_for_tests()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.project = create_project("אמלט", root=self.root)
        self.lecture = save_lecture(
            self.project["id"],
            transcript="תמלול גולמי",
            course="אמלט",
            root=self.root,
        )

    def tearDown(self):
        reset_for_tests()
        self._tmp.cleanup()

    def _wait(self, status: str, timeout: float = 2.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            job = snapshot()
            if job and job.status == status:
                return job
            time.sleep(0.02)
        self.fail(f"job did not reach {status}: {snapshot()}")

    def test_pipeline_job_writes_summary_to_the_lecture(self):
        def fake_clean(transcript, course="", terms="", model="", api_key=None):
            return "תמלול נקי"

        def fake_summarize(cleaned, course="", model="", api_key=None):
            return "סיכום"

        with patch("jobs.save_lecture", side_effect=lambda *args, **kwargs: save_lecture(*args, root=self.root, **kwargs)):
            with patch("jobs.get_lecture", side_effect=lambda *args, **kwargs: get_lecture(*args, root=self.root, **kwargs)):
                start_pipeline_job(
                    project_id=self.project["id"],
                    lecture_id=self.lecture["id"],
                    transcript="תמלול גולמי",
                    course="אמלט",
                    clean_fn=fake_clean,
                    summarize_fn=fake_summarize,
                )
                self.assertTrue(is_running() or snapshot().status == "done")
                started = snapshot()
                self.assertGreater(started.started_at, 0)
                job = self._wait("done")
        self.assertEqual(job.cleaned, "תמלול נקי")
        self.assertEqual(job.started_at, started.started_at)
        self.assertEqual(job.summary, "סיכום")
        saved = get_lecture(self.project["id"], self.lecture["id"], root=self.root)
        self.assertEqual(saved["cleaned"], "תמלול נקי")
        self.assertEqual(saved["summary"], "סיכום")
        self.assertEqual(saved["job_status"], "")

    def test_missing_key_is_saved_on_the_lecture(self):
        def boom(*args, **kwargs):
            raise RuntimeError("חסר מפתח API. הזינו מפתח מקומי אחרי לחיצה על Summe, או הגדירו את המשתנה GEMINI_API_KEY.")

        with patch("jobs.save_lecture", side_effect=lambda *args, **kwargs: save_lecture(*args, root=self.root, **kwargs)):
            with patch("jobs.get_lecture", side_effect=lambda *args, **kwargs: get_lecture(*args, root=self.root, **kwargs)):
                start_pipeline_job(
                    project_id=self.project["id"],
                    lecture_id=self.lecture["id"],
                    transcript="תמלול גולמי",
                    clean_fn=boom,
                    summarize_fn=boom,
                )
                job = self._wait("error")
        self.assertIn("חסר מפתח", job.error)
        saved = get_lecture(self.project["id"], self.lecture["id"], root=self.root)
        self.assertEqual(saved["transcript"], "תמלול גולמי")
        self.assertEqual(saved["job_status"], "error")
        self.assertIn("חסר מפתח", saved["job_error"])

    def test_second_start_does_not_replace_a_running_job(self):
        started = []

        def slow_clean(transcript, course="", terms="", model="", api_key=None):
            started.append("clean")
            time.sleep(0.3)
            return "נקי"

        def fake_summarize(cleaned, course="", model="", api_key=None):
            return "סיכום"

        with patch("jobs.save_lecture", side_effect=lambda *args, **kwargs: save_lecture(*args, root=self.root, **kwargs)):
            with patch("jobs.get_lecture", side_effect=lambda *args, **kwargs: get_lecture(*args, root=self.root, **kwargs)):
                first = start_pipeline_job(
                    project_id=self.project["id"],
                    lecture_id=self.lecture["id"],
                    transcript="תמלול גולמי",
                    clean_fn=slow_clean,
                    summarize_fn=fake_summarize,
                )
                second = start_pipeline_job(
                    project_id=self.project["id"],
                    lecture_id=self.lecture["id"],
                    transcript="תמלול גולמי",
                    clean_fn=slow_clean,
                    summarize_fn=fake_summarize,
                )
                self.assertEqual(first.job_id, second.job_id)
                self.assertEqual(first.started_at, second.started_at)
                self._wait("done")
        self.assertEqual(started, ["clean"])

    def test_another_lecture_cannot_overwrite_a_running_job(self):
        other = save_lecture(self.project["id"], transcript="הרצאה אחרת", root=self.root)

        def slow_clean(transcript, course="", terms="", model="", api_key=None):
            time.sleep(0.3)
            return "נקי"

        def fake_summarize(cleaned, course="", model="", api_key=None):
            return "סיכום"

        with patch("jobs.save_lecture", side_effect=lambda *args, **kwargs: save_lecture(*args, root=self.root, **kwargs)):
            with patch("jobs.get_lecture", side_effect=lambda *args, **kwargs: get_lecture(*args, root=self.root, **kwargs)):
                start_pipeline_job(
                    project_id=self.project["id"],
                    lecture_id=self.lecture["id"],
                    transcript="תמלול גולמי",
                    clean_fn=slow_clean,
                    summarize_fn=fake_summarize,
                )
                with self.assertRaises(RuntimeError):
                    start_pipeline_job(
                        project_id=self.project["id"],
                        lecture_id=other["id"],
                        transcript="הרצאה אחרת",
                        clean_fn=slow_clean,
                        summarize_fn=fake_summarize,
                    )
                self._wait("done")
        saved = get_lecture(self.project["id"], other["id"], root=self.root)
        self.assertEqual(saved["transcript"], "הרצאה אחרת")
        self.assertFalse(saved.get("summary"))


if __name__ == "__main__":
    unittest.main()
