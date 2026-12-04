import csv
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
EVAL_DB = ROOT / "eval" / "results" / "evaluation.db"

os.chdir(ROOT)
(ROOT / "eval" / "results").mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = "sqlite:///eval/results/evaluation.db"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.config import settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.ingest.indexer import run_project_indexing  # noqa: E402
from app.models import CodeUnit, LLMCall, Project, Question, SessionModel  # noqa: E402
from app.llm.registry import registry_snapshot  # noqa: E402

Base.metadata.create_all(bind=engine)
FIXTURE_REPO = BACKEND / "tests" / "fixtures" / "sample_repo"
EVALUATION_ERRORS = (OSError, RuntimeError, ValueError, SQLAlchemyError)


def run_metadata() -> Dict[str, Any]:
    try:
        commit_sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        commit_sha = "NOT AVAILABLE"
    registry = registry_snapshot()
    return {
        "commit_sha": commit_sha,
        "model_names": sorted({item["model"] for item in registry.values()}),
        "prompt_versions": {name: item["prompt_version"] for name, item in registry.items()},
    }


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    payload = dict(payload)
    payload.setdefault("run_metadata", run_metadata())
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.strip():
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: each JSONL row must be an object")
            rows.append(row)
    return rows


def write_jsonl(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = run_metadata()
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        "".join(json.dumps({**row, "run_metadata": metadata}, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    temporary.replace(path)


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, columns: List[str], rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def require_live_key() -> None:
    key = settings.GROQ_API_KEY.strip()
    if not key or key.startswith("mock_") or "your_groq_api_key_here" in key:
        raise RuntimeError("A valid GROQ_API_KEY is required. Add it to the ignored .env file.")


def resolve_project(db, identifier: Optional[str] = None) -> Project:
    query = db.query(Project)
    if identifier:
        project = query.filter(Project.id == identifier).first()
        if project is None:
            project = query.filter(Project.name == identifier).first()
        if project is None:
            project = query.filter(Project.repo_url == identifier).first()
    else:
        project = query.filter(Project.repo_url == str(FIXTURE_REPO)).order_by(Project.created_at.desc()).first()
    if project is None:
        raise RuntimeError(
            "No evaluation project is indexed. Run eval/scripts/ingest_all.py or use the fixture project."
        )
    return project


def ensure_project(repo_url: str, commit_sha: Optional[str] = None, name: Optional[str] = None) -> Project:
    db = SessionLocal()
    try:
        project = db.query(Project).filter(Project.repo_url == repo_url).order_by(Project.created_at.desc()).first()
        if project is None:
            project = Project(
                id=str(uuid.uuid4()),
                name=name or Path(repo_url).name or "evaluation-project",
                repo_url=repo_url,
                commit_sha=commit_sha or "HEAD",
                status="pending",
            )
            db.add(project)
            db.commit()
            db.refresh(project)

        if project.status != "ready" or not project.code_units:
            project.code_units.clear()
            project.edges.clear()
            project.report_chunks.clear()
            project.status = "pending"
            db.commit()
            run_project_indexing(
                project_id=project.id,
                repo_url=repo_url,
                commit_sha=commit_sha,
                db=db,
            )
            db.refresh(project)
        return project
    finally:
        db.close()


def ensure_fixture_project() -> Project:
    return ensure_project(str(FIXTURE_REPO), name="sample-retrieval-repo")


def create_session(db, project_id: str, max_questions: int = 50) -> SessionModel:
    session = SessionModel(
        id=str(uuid.uuid4()),
        project_id=project_id,
        difficulty="intermediate",
        focus_categories=[],
        max_questions=max_questions,
        status="in_progress",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def create_client(model: Optional[str] = None, use_cache: bool = True):
    require_live_key()
    from app.llm.client import LLMClient

    return LLMClient(model=model or settings.LLM_MODEL, use_cache=use_cache)


def find_unit(db, project_id: str, identifier: str) -> Optional[CodeUnit]:
    unit = db.query(CodeUnit).filter(CodeUnit.project_id == project_id, CodeUnit.id == identifier).first()
    if unit:
        return unit
    return (
        db.query(CodeUnit).filter(CodeUnit.project_id == project_id, CodeUnit.qualified_name == identifier).first()
        or db.query(CodeUnit).filter(CodeUnit.project_id == project_id, CodeUnit.name == identifier).first()
    )


def llm_calls_since(db, since) -> List[LLMCall]:
    return db.query(LLMCall).filter(LLMCall.created_at >= since).order_by(LLMCall.created_at.asc()).all()


def question_export(question: Question, db) -> Dict[str, Any]:
    evidence = db.query(CodeUnit).filter(CodeUnit.id.in_(question.evidence_unit_ids or [])).all()
    return {
        "question_id": question.id,
        "session_id": question.session_id,
        "topic_id": question.topic_id,
        "model": question.model,
        "category": question.category,
        "difficulty": question.difficulty,
        "question": question.text,
        "key_points": question.key_points or [],
        "evidence_unit_ids": question.evidence_unit_ids or [],
        "evidence": [
            {
                "unit_id": unit.id,
                "file_path": unit.file_path,
                "qualified_name": unit.qualified_name,
                "start_line": unit.start_line,
                "end_line": unit.end_line,
                "source": unit.source,
            }
            for unit in evidence
        ],
    }
