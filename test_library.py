"""Checks for local project and lecture storage. No model calls."""

import json
import tempfile
import unittest
from pathlib import Path

from library import (
    KIND_GENERAL,
    KIND_READY,
    create_project,
    delete_lecture,
    delete_project,
    get_lecture,
    get_project,
    infer_project_kind,
    lecture_job_label,
    lecture_title,
    list_lectures,
    list_projects,
    project_is_ready,
    rename_lecture,
    rename_project,
    save_lecture,
    set_project_kind,
)


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_create_and_list_projects(self):
        first = create_project("אמלט", root=self.root)
        second = create_project("חשבון", root=self.root)
        names = [item["name"] for item in list_projects(root=self.root)]
        self.assertEqual(set(names), {"אמלט", "חשבון"})
        self.assertEqual(get_project(first["id"], root=self.root)["name"], "אמלט")
        self.assertEqual(get_project(second["id"], root=self.root)["name"], "חשבון")
        self.assertEqual(first["kind"], KIND_GENERAL)
        self.assertEqual(get_project(first["id"], root=self.root)["kind"], KIND_GENERAL)
        self.assertFalse(project_is_ready(get_project(first["id"], root=self.root)))

    def test_empty_project_name_is_rejected(self):
        with self.assertRaises(ValueError):
            create_project("   ", root=self.root)

    def test_rename_project_keeps_id_and_lectures(self):
        project = create_project("אמלט", root=self.root)
        saved = save_lecture(
            project["id"],
            course="אמלט",
            transcript="תמלול של אמלט",
            summary="סיכום של אמלט",
            root=self.root,
        )
        renamed = rename_project(project["id"], "  אמריקה הלטינית  ", root=self.root)
        self.assertEqual(renamed["id"], project["id"])
        self.assertEqual(renamed["name"], "אמריקה הלטינית")
        loaded = get_project(project["id"], root=self.root)
        self.assertEqual(loaded["id"], project["id"])
        self.assertEqual(loaded["name"], "אמריקה הלטינית")
        names = [item["name"] for item in list_projects(root=self.root)]
        self.assertEqual(names, ["אמריקה הלטינית"])
        lectures = list_lectures(project["id"], root=self.root)
        self.assertEqual(len(lectures), 1)
        self.assertEqual(lectures[0]["id"], saved["id"])
        self.assertEqual(lectures[0]["transcript"], "תמלול של אמלט")
        self.assertEqual(get_lecture(project["id"], saved["id"], root=self.root)["summary"], "סיכום של אמלט")

    def test_empty_rename_is_rejected(self):
        project = create_project("אמלט", root=self.root)
        with self.assertRaises(ValueError):
            rename_project(project["id"], "   ", root=self.root)
        self.assertEqual(get_project(project["id"], root=self.root)["name"], "אמלט")
        self.assertEqual(get_project(project["id"], root=self.root)["id"], project["id"])

    def test_rename_missing_project_is_rejected(self):
        with self.assertRaises(ValueError):
            rename_project("missingproject", "שם חדש", root=self.root)

    def test_lectures_stay_inside_their_project(self):
        amlat = create_project("אמלט", root=self.root)
        calculus = create_project("חשבון", root=self.root)
        saved = save_lecture(
            amlat["id"],
            course="אמלט",
            transcript="תמלול של אמלט",
            summary="סיכום של אמלט",
            root=self.root,
        )
        save_lecture(
            calculus["id"],
            course="חשבון",
            transcript="תמלול של חשבון",
            root=self.root,
        )
        amlat_lectures = list_lectures(amlat["id"], root=self.root)
        calculus_lectures = list_lectures(calculus["id"], root=self.root)
        self.assertEqual(len(amlat_lectures), 1)
        self.assertEqual(amlat_lectures[0]["transcript"], "תמלול של אמלט")
        self.assertEqual(len(calculus_lectures), 1)
        self.assertEqual(calculus_lectures[0]["transcript"], "תמלול של חשבון")
        loaded = get_lecture(amlat["id"], saved["id"], root=self.root)
        self.assertEqual(loaded["summary"], "סיכום של אמלט")
        self.assertIsNone(get_lecture(calculus["id"], saved["id"], root=self.root))

    def test_save_lecture_updates_the_same_record(self):
        project = create_project("אמלט", root=self.root)
        first = save_lecture(project["id"], transcript="טיוטה", root=self.root)
        updated = save_lecture(
            project["id"],
            lecture_id=first["id"],
            course="אמלט",
            transcript="טיוטה",
            cleaned="נקי",
            summary="סיכום",
            root=self.root,
        )
        lectures = list_lectures(project["id"], root=self.root)
        self.assertEqual(len(lectures), 1)
        self.assertEqual(updated["id"], first["id"])
        self.assertEqual(lectures[0]["cleaned"], "נקי")
        self.assertEqual(lecture_title(lectures[0]), "אמלט")

    def test_refresh_reads_projects_from_disk(self):
        created = create_project("אמלט", root=self.root)
        save_lecture(created["id"], transcript="נשמר", root=self.root)
        again = list_projects(root=self.root)
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["id"], created["id"])
        self.assertEqual(list_lectures(created["id"], root=self.root)[0]["transcript"], "נשמר")

    def test_running_lecture_can_be_saved_before_transcript(self):
        project = create_project("אמלט", root=self.root)
        saved = save_lecture(
            project["id"],
            transcript="",
            job_status="running",
            job_stage="transcribe",
            root=self.root,
        )
        loaded = get_lecture(project["id"], saved["id"], root=self.root)
        self.assertEqual(loaded["job_status"], "running")
        self.assertEqual(lecture_job_label(loaded), "תמלול")
        self.assertEqual(lecture_title(loaded), "הרצאה בעבודה")

    def test_rename_lecture_keeps_transcript_and_course(self):
        project = create_project("אמלט", root=self.root)
        saved = save_lecture(
            project["id"],
            course="אמלט",
            transcript="תמלול של אמלט",
            summary="סיכום של אמלט",
            root=self.root,
        )
        renamed = rename_lecture(project["id"], saved["id"], "  שיעור 3  ", root=self.root)
        self.assertEqual(renamed["id"], saved["id"])
        self.assertEqual(renamed["title"], "שיעור 3")
        self.assertEqual(renamed["course"], "אמלט")
        self.assertEqual(renamed["transcript"], "תמלול של אמלט")
        loaded = get_lecture(project["id"], saved["id"], root=self.root)
        self.assertEqual(lecture_title(loaded), "שיעור 3")
        updated = save_lecture(
            project["id"],
            lecture_id=saved["id"],
            course="אמלט",
            transcript="תמלול של אמלט",
            cleaned="נקי",
            root=self.root,
        )
        self.assertEqual(updated["title"], "שיעור 3")
        self.assertEqual(lecture_title(updated), "שיעור 3")

    def test_empty_lecture_rename_is_rejected(self):
        project = create_project("אמלט", root=self.root)
        saved = save_lecture(project["id"], transcript="תמלול", root=self.root)
        with self.assertRaises(ValueError):
            rename_lecture(project["id"], saved["id"], "   ", root=self.root)
        loaded = get_lecture(project["id"], saved["id"], root=self.root)
        self.assertEqual(lecture_title(loaded), "הרצאה")

    def test_delete_project_removes_its_lectures(self):
        keep = create_project("חשבון", root=self.root)
        gone = create_project("אמלט", root=self.root)
        save_lecture(gone["id"], transcript="תמלול של אמלט", root=self.root)
        save_lecture(keep["id"], transcript="תמלול של חשבון", root=self.root)
        delete_project(gone["id"], root=self.root)
        self.assertIsNone(get_project(gone["id"], root=self.root))
        self.assertEqual(list_lectures(gone["id"], root=self.root), [])
        names = [item["name"] for item in list_projects(root=self.root)]
        self.assertEqual(names, ["חשבון"])
        self.assertEqual(list_lectures(keep["id"], root=self.root)[0]["transcript"], "תמלול של חשבון")

    def test_delete_missing_project_is_rejected(self):
        with self.assertRaises(ValueError):
            delete_project("missingproject", root=self.root)

    def test_delete_lecture_leaves_the_others(self):
        project = create_project("אמלט", root=self.root)
        keep = save_lecture(
            project["id"],
            course="אמלט",
            transcript="תמלול שנשאר",
            summary="סיכום שנשאר",
            root=self.root,
        )
        gone = save_lecture(
            project["id"],
            course="אמלט",
            transcript="תמלול למחיקה",
            summary="סיכום למחיקה",
            root=self.root,
        )
        delete_lecture(project["id"], gone["id"], root=self.root)
        self.assertIsNone(get_lecture(project["id"], gone["id"], root=self.root))
        remaining = list_lectures(project["id"], root=self.root)
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["id"], keep["id"])
        self.assertEqual(remaining[0]["transcript"], "תמלול שנשאר")
        self.assertEqual(remaining[0]["summary"], "סיכום שנשאר")
        self.assertEqual(get_project(project["id"], root=self.root)["name"], "אמלט")
        self.assertEqual([item["name"] for item in list_projects(root=self.root)], ["אמלט"])

    def test_delete_missing_lecture_is_rejected(self):
        project = create_project("אמלט", root=self.root)
        saved = save_lecture(project["id"], transcript="תמלול", root=self.root)
        with self.assertRaises(ValueError):
            delete_lecture(project["id"], "missinglecture", root=self.root)
        loaded = get_lecture(project["id"], saved["id"], root=self.root)
        self.assertEqual(loaded["transcript"], "תמלול")
        self.assertEqual(len(list_lectures(project["id"], root=self.root)), 1)

    def _write_legacy_project(self, project_id: str, name: str) -> Path:
        folder = self.root / project_id
        (folder / "lectures").mkdir(parents=True, exist_ok=True)
        path = folder / "project.json"
        path.write_text(
            '{\n  "id": "%s",\n  "name": "%s",\n  "created_at": "2026-12-30T00:00:00+00:00",\n  "updated_at": "2026-12-30T00:00:00+00:00"\n}\n'
            % (project_id, name),
            encoding="utf-8",
        )
        return path

    def _write_legacy_lecture(self, project_id: str, lecture_id: str, **fields) -> None:
        folder = self.root / project_id / "lectures"
        folder.mkdir(parents=True, exist_ok=True)
        payload = {
            "id": lecture_id,
            "project_id": project_id,
            "title": "",
            "course": "",
            "terms": "",
            "transcript": "",
            "cleaned": "",
            "summary": "",
            "result_md": "",
            "source": "",
            "job_status": "",
            "job_stage": "",
            "job_error": "",
            "created_at": "2026-12-30T00:00:00+00:00",
            "updated_at": "2026-12-30T00:00:00+00:00",
        }
        payload.update(fields)
        (folder / f"{lecture_id}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def test_missing_kind_on_empty_project_is_inferred_general_and_saved(self):
        path = self._write_legacy_project("emptyproj", "ריק")
        loaded = get_project("emptyproj", root=self.root)
        self.assertEqual(loaded["kind"], KIND_GENERAL)
        self.assertEqual(infer_project_kind("emptyproj", root=self.root), KIND_GENERAL)
        saved = path.read_text(encoding="utf-8")
        self.assertIn('"kind": "general"', saved)

    def test_missing_kind_with_unfinished_lecture_stays_general(self):
        self._write_legacy_project("draftproj", "טיוטה")
        self._write_legacy_lecture("draftproj", "draftlecture", transcript="תמלול בלי סיכום")
        loaded = get_project("draftproj", root=self.root)
        self.assertEqual(loaded["kind"], KIND_GENERAL)
        self.assertFalse(project_is_ready(loaded))

    def test_missing_kind_with_finished_summary_becomes_ready_and_saved(self):
        path = self._write_legacy_project("readyproj", "מוכן")
        self._write_legacy_lecture(
            "readyproj",
            "readylecture",
            transcript="תמלול",
            summary="סיכום מוכן",
        )
        loaded = get_project("readyproj", root=self.root)
        self.assertEqual(loaded["kind"], KIND_READY)
        self.assertTrue(project_is_ready(loaded))
        self.assertIn('"kind": "ready"', path.read_text(encoding="utf-8"))
        listed = list_projects(root=self.root)
        self.assertEqual(listed[0]["kind"], KIND_READY)

    def test_mark_project_ready_and_return_to_general(self):
        project = create_project("אמלט", root=self.root)
        save_lecture(
            project["id"],
            transcript="תמלול",
            summary="סיכום",
            root=self.root,
        )
        marked = set_project_kind(project["id"], KIND_READY, root=self.root)
        self.assertEqual(marked["kind"], KIND_READY)
        self.assertTrue(project_is_ready(get_project(project["id"], root=self.root)))
        returned = set_project_kind(project["id"], KIND_GENERAL, root=self.root)
        self.assertEqual(returned["kind"], KIND_GENERAL)
        loaded = get_project(project["id"], root=self.root)
        self.assertEqual(loaded["kind"], KIND_GENERAL)
        self.assertFalse(project_is_ready(loaded))
        self.assertEqual(list_lectures(project["id"], root=self.root)[0]["summary"], "סיכום")

    def test_explicit_general_kind_is_not_overwritten_by_summaries(self):
        project = create_project("אמלט", root=self.root)
        save_lecture(
            project["id"],
            transcript="תמלול",
            summary="סיכום",
            root=self.root,
        )
        set_project_kind(project["id"], KIND_GENERAL, root=self.root)
        loaded = get_project(project["id"], root=self.root)
        self.assertEqual(loaded["kind"], KIND_GENERAL)

    def test_rename_keeps_project_kind(self):
        project = create_project("אמלט", root=self.root)
        set_project_kind(project["id"], KIND_READY, root=self.root)
        renamed = rename_project(project["id"], "אמריקה הלטינית", root=self.root)
        self.assertEqual(renamed["kind"], KIND_READY)
        self.assertEqual(get_project(project["id"], root=self.root)["kind"], KIND_READY)

    def test_invalid_project_kind_is_rejected(self):
        project = create_project("אמלט", root=self.root)
        with self.assertRaises(ValueError):
            set_project_kind(project["id"], "archive", root=self.root)
        self.assertEqual(get_project(project["id"], root=self.root)["kind"], KIND_GENERAL)


if __name__ == "__main__":
    unittest.main()
