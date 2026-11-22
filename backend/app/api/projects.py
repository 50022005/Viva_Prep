import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import get_db
from app.ingest.indexer import run_project_indexing
from app.models import Project
from app.schemas import ProjectResponse

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse)
def create_project(
    background_tasks: BackgroundTasks,
    repo_url: str = Form(...),
    commit_sha: Optional[str] = Form(None),
    report: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """
    Start ingestion for a project repository and optional PDF report.
    Executes parsing, graph building, and indexing in a background task.
    """
    report_filename = None
    report_saved_path = None

    if report and report.filename:
        report_filename = report.filename
        temp_dir = Path(tempfile.mkdtemp(prefix="vivaprep_report_"))
        report_saved_path = str(temp_dir / report.filename)
        with open(report_saved_path, "wb") as buffer:
            shutil.copyfileobj(report.file, buffer)

    proj_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    project = Project(
        name=proj_name,
        repo_url=repo_url,
        commit_sha=commit_sha or "HEAD",
        report_filename=report_filename,
        status="pending",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Launch ingestion background task
    background_tasks.add_task(
        run_project_indexing,
        project_id=project.id,
        repo_url=repo_url,
        commit_sha=commit_sha,
        report_file_path=report_saved_path,
    )

    return ProjectResponse(
        id=project.id,
        name=project.name,
        repo_url=project.repo_url,
        commit_sha=project.commit_sha,
        report_filename=project.report_filename,
        status=project.status,
        created_at=project.created_at,
        code_units_count=0,
        edges_count=0,
        report_chunks_count=0,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db)):
    """Retrieve project metadata, code units count, edges count, and ingestion status."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return ProjectResponse(
        id=project.id,
        name=project.name,
        repo_url=project.repo_url,
        commit_sha=project.commit_sha,
        report_filename=project.report_filename,
        status=project.status,
        created_at=project.created_at,
        code_units_count=len(project.code_units),
        edges_count=len(project.edges),
        report_chunks_count=len(project.report_chunks),
    )
