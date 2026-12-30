"""Local project and lecture storage for Summe."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).with_name("library")
_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
KIND_GENERAL = "general"
KIND_READY = "ready"
_VALID_KINDS = {KIND_GENERAL, KIND_READY}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _root(root: Path | None = None) -> Path:
    path = Path(root) if root is not None else ROOT
    path.mkdir(parents=True, exist_ok=True)
    return path


def _require_id(value: str, label: str) -> str:
    text = (value or "").strip()
    if not text or not _SAFE_ID.match(text):
        raise ValueError(f"מזהה {label} אינו תקין.")
    return text


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _project_dir(project_id: str, root: Path | None = None) -> Path:
    return _root(root) / _require_id(project_id, "פרויקט")


def _lecture_path(project_id: str, lecture_id: str, root: Path | None = None) -> Path:
    return _project_dir(project_id, root) / "lectures" / f"{_require_id(lecture_id, 'הרצאה')}.json"


def _normalize_kind(value: object) -> str:
    kind = str(value or "").strip().lower()
    return kind if kind in _VALID_KINDS else ""


def lecture_has_finished_summary(lecture: dict) -> bool:
    return bool(str(lecture.get("summary") or "").strip())


def infer_project_kind(project_id: str, root: Path | None = None) -> str:
    for lecture in list_lectures(project_id, root):
        if lecture_has_finished_summary(lecture):
            return KIND_READY
    return KIND_GENERAL


def _ensure_project_kind(project: dict, root: Path | None = None) -> dict:
    kind = _normalize_kind(project.get("kind"))
    if kind:
        project["kind"] = kind
        return project
    project_id = str(project.get("id") or "")
    project["kind"] = infer_project_kind(project_id, root)
    _write_json(_project_dir(project_id, root) / "project.json", project)
    return project


def project_is_ready(project: dict | None) -> bool:
    if not project:
        return False
    return _normalize_kind(project.get("kind")) == KIND_READY


def list_projects(root: Path | None = None) -> list[dict]:
    projects: list[dict] = []
    base = _root(root)
    for folder in base.iterdir():
        meta = folder / "project.json"
        if not folder.is_dir() or not meta.is_file():
            continue
        try:
            data = _read_json(meta)
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict) or not data.get("id") or not data.get("name"):
            continue
        project = get_project(str(data["id"]), root)
        if not project:
            continue
        projects.append(
            {
                "id": str(project["id"]),
                "name": str(project["name"]),
                "kind": str(project.get("kind") or KIND_GENERAL),
                "created_at": str(project.get("created_at") or ""),
                "updated_at": str(project.get("updated_at") or project.get("created_at") or ""),
            }
        )
    projects.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
    return projects


def create_project(name: str, root: Path | None = None) -> dict:
    title = (name or "").strip()
    if not title:
        raise ValueError("תנו שם לפרויקט.")
    project_id = uuid.uuid4().hex
    now = _now()
    payload = {
        "id": project_id,
        "name": title,
        "kind": KIND_GENERAL,
        "created_at": now,
        "updated_at": now,
    }
    folder = _project_dir(project_id, root)
    (folder / "lectures").mkdir(parents=True, exist_ok=True)
    _write_json(folder / "project.json", payload)
    return payload


def rename_project(project_id: str, name: str, root: Path | None = None) -> dict:
    title = (name or "").strip()
    if not title:
        raise ValueError("תנו שם לפרויקט.")
    project = get_project(project_id, root)
    if not project:
        raise ValueError("הפרויקט לא נמצא.")
    project["name"] = title
    project["updated_at"] = _now()
    _write_json(_project_dir(project_id, root) / "project.json", project)
    return project


def delete_project(project_id: str, root: Path | None = None) -> None:
    project = get_project(project_id, root)
    if not project:
        raise ValueError("הפרויקט לא נמצא.")
    folder = _project_dir(project_id, root)
    shutil.rmtree(folder)


def get_project(project_id: str, root: Path | None = None) -> dict | None:
    try:
        path = _project_dir(project_id, root) / "project.json"
    except ValueError:
        return None
    if not path.is_file():
        return None
    try:
        data = _read_json(path)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not data.get("id"):
        return None
    return _ensure_project_kind(data, root)


def set_project_kind(project_id: str, kind: str, root: Path | None = None) -> dict:
    wanted = _normalize_kind(kind)
    if not wanted:
        raise ValueError("סוג הפרויקט אינו תקין.")
    project = get_project(project_id, root)
    if not project:
        raise ValueError("הפרויקט לא נמצא.")
    project["kind"] = wanted
    project["updated_at"] = _now()
    _write_json(_project_dir(project_id, root) / "project.json", project)
    return project


def touch_project(project_id: str, root: Path | None = None) -> None:
    project = get_project(project_id, root)
    if not project:
        return
    project["updated_at"] = _now()
    _write_json(_project_dir(project_id, root) / "project.json", project)


def list_lectures(project_id: str, root: Path | None = None) -> list[dict]:
    lectures: list[dict] = []
    try:
        folder = _project_dir(project_id, root) / "lectures"
    except ValueError:
        return []
    if not folder.is_dir():
        return []
    for path in folder.glob("*.json"):
        try:
            data = _read_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and data.get("id"):
            lectures.append(data)
    lectures.sort(key=lambda item: str(item.get("updated_at") or item.get("created_at") or ""), reverse=True)
    return lectures


def get_lecture(project_id: str, lecture_id: str, root: Path | None = None) -> dict | None:
    try:
        path = _lecture_path(project_id, lecture_id, root)
    except ValueError:
        return None
    if not path.is_file():
        return None
    try:
        data = _read_json(path)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not data.get("id"):
        return None
    return data


def save_lecture(
    project_id: str,
    *,
    lecture_id: str = "",
    course: str = "",
    terms: str = "",
    transcript: str = "",
    cleaned: str = "",
    summary: str = "",
    result_md: str = "",
    source: str = "",
    job_status: str = "",
    job_stage: str = "",
    job_error: str = "",
    title: str | None = None,
    root: Path | None = None,
) -> dict:
    if not get_project(project_id, root):
        raise ValueError("הפרויקט לא נמצא.")
    text = (transcript or "").strip()
    status = (job_status or "").strip()
    if not text and status not in {"running", "error"}:
        raise ValueError("אין תמלול לשמירה.")
    now = _now()
    existing = get_lecture(project_id, lecture_id, root) if lecture_id else None
    if title is None:
        kept_title = str(existing.get("title") or "").strip() if existing else ""
    else:
        kept_title = title.strip()
    payload = {
        "id": existing["id"] if existing else (lecture_id.strip() or uuid.uuid4().hex),
        "project_id": project_id,
        "title": kept_title,
        "course": (course or "").strip(),
        "terms": (terms or "").strip(),
        "transcript": text,
        "cleaned": (cleaned or "").strip(),
        "summary": (summary or "").strip(),
        "result_md": (result_md or "").strip(),
        "source": (source or "").strip(),
        "job_status": status,
        "job_stage": (job_stage or "").strip(),
        "job_error": (job_error or "").strip(),
        "created_at": str(existing.get("created_at") or now) if existing else now,
        "updated_at": now,
    }
    _require_id(payload["id"], "הרצאה")
    _write_json(_lecture_path(project_id, payload["id"], root), payload)
    touch_project(project_id, root)
    return payload


def delete_lecture(project_id: str, lecture_id: str, root: Path | None = None) -> None:
    if not get_project(project_id, root):
        raise ValueError("הפרויקט לא נמצא.")
    lecture = get_lecture(project_id, lecture_id, root)
    if not lecture:
        raise ValueError("ההרצאה לא נמצאה.")
    path = _lecture_path(project_id, lecture_id, root)
    path.unlink()
    touch_project(project_id, root)


def rename_lecture(project_id: str, lecture_id: str, title: str, root: Path | None = None) -> dict:
    name = (title or "").strip()
    if not name:
        raise ValueError("תנו שם להרצאה.")
    lecture = get_lecture(project_id, lecture_id, root)
    if not lecture:
        raise ValueError("ההרצאה לא נמצאה.")
    lecture["title"] = name
    lecture["updated_at"] = _now()
    _write_json(_lecture_path(project_id, lecture_id, root), lecture)
    touch_project(project_id, root)
    return lecture


def lecture_title(lecture: dict) -> str:
    custom = str(lecture.get("title") or "").strip()
    if custom:
        return custom
    course = str(lecture.get("course") or "").strip()
    if course:
        return course
    summary = str(lecture.get("summary") or "").strip()
    if summary:
        first = summary.splitlines()[0].lstrip("#").strip()
        if first:
            return first[:80]
    if str(lecture.get("job_status") or "").strip() == "running":
        return "הרצאה בעבודה"
    return "הרצאה"


def lecture_job_label(lecture: dict) -> str:
    status = str(lecture.get("job_status") or "").strip()
    stage = str(lecture.get("job_stage") or "").strip()
    labels = {"transcribe": "תמלול", "clean": "ניקוי", "summarize": "סיכום"}
    if status == "running":
        return labels.get(stage, "עבודה")
    if status == "error":
        return "שגיאה"
    return ""
