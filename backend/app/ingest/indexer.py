import logging
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.ingest.callgraph import build_call_graph
from app.ingest.github import clone_or_fetch_repo, collect_python_files
from app.ingest.parser import ParsedUnit, parse_python_file
from app.ingest.report import parse_pdf_report
from app.models import CodeUnit, Edge, Project, ReportChunk, UserGitHubCredential
from app.retrieval.embed import get_embedding_service, prepare_unit_embedding_text
from app.security import decrypt_github_token

logger = logging.getLogger("vivaprep.ingest.indexer")


def run_project_indexing(
    project_id: str,
    repo_url: str,
    commit_sha: Optional[str] = None,
    report_file_path: Optional[str] = None,
    db: Optional[Session] = None,
) -> Project:
    """
    End-to-end ingestion pipeline:
    1. Clone repo & resolve commit SHA
    2. Parse Python files into syntax units
    3. Construct call and import edges
    4. Parse and chunk report PDF if provided
    5. Compute embeddings
    6. Save to database and mark project ready
    """
    should_close = False
    if db is None:
        db = SessionLocal()
        should_close = True

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        if should_close:
            db.close()
        raise ValueError(f"Project {project_id} not found in database.")

    try:
        project.status = "ingesting"
        db.commit()

        # Step 1: Fetch repository
        github_token = None
        credential = (
            db.query(UserGitHubCredential).filter(UserGitHubCredential.user_id == project.owner_id).first()
            if project.owner_id
            else None
        )
        if credential:
            github_token = decrypt_github_token(credential.encrypted_token)
        repo_dir, resolved_sha = clone_or_fetch_repo(repo_url, commit_sha=commit_sha, github_token=github_token)
        project.commit_sha = resolved_sha
        project.repository_path = str(repo_dir)
        db.commit()

        # Step 2: Collect & Parse Python files
        py_files = collect_python_files(repo_dir)
        all_parsed_units: List[ParsedUnit] = []
        for py_file in py_files:
            units = parse_python_file(py_file, repo_dir)
            all_parsed_units.extend(units)

        logger.info(f"Parsed {len(all_parsed_units)} syntax units across {len(py_files)} files.")

        # Step 3: Assign IDs and build Call Graph
        units_with_ids: List[Tuple[str, ParsedUnit]] = [(str(uuid.uuid4()), u) for u in all_parsed_units]
        edge_data_list = build_call_graph(units_with_ids)

        # Step 4: Compute Embeddings for CodeUnits
        embedder = get_embedding_service()
        embedding_texts = [
            prepare_unit_embedding_text(u.source, u.docstring or "", u.signature) for _, u in units_with_ids
        ]
        unit_vectors = embedder.embed_texts(embedding_texts)

        # Create CodeUnit database objects
        code_units: List[CodeUnit] = []
        for (uid, u), vec in zip(units_with_ids, unit_vectors, strict=False):
            code_units.append(
                CodeUnit(
                    id=uid,
                    project_id=project.id,
                    file_path=u.file_path,
                    name=u.name,
                    qualified_name=u.qualified_name,
                    kind=u.kind,
                    start_line=u.start_line,
                    end_line=u.end_line,
                    source=u.source,
                    docstring=u.docstring,
                    embedding=vec,
                )
            )

        # Create Edge database objects
        edges: List[Edge] = [
            Edge(
                id=str(uuid.uuid4()),
                project_id=project.id,
                src_unit_id=ed.src_unit_id,
                dst_unit_id=ed.dst_unit_id,
                dst_name=ed.dst_name,
                kind=ed.kind,
            )
            for ed in edge_data_list
        ]

        # Step 5: Parse and embed project report if provided
        report_chunks: List[ReportChunk] = []
        if report_file_path and Path(report_file_path).exists():
            parsed_chunks = parse_pdf_report(Path(report_file_path))
            if parsed_chunks:
                chunk_texts = [c.text for c in parsed_chunks]
                chunk_vectors = embedder.embed_texts(chunk_texts)
                for c, vec in zip(parsed_chunks, chunk_vectors, strict=False):
                    report_chunks.append(
                        ReportChunk(
                            id=str(uuid.uuid4()),
                            project_id=project.id,
                            section=c.section,
                            page=c.page,
                            text=c.text,
                            embedding=vec,
                        )
                    )

        # Step 6: Commit all to database
        db.add_all(code_units)
        db.add_all(edges)
        db.add_all(report_chunks)
        project.status = "ready"
        db.commit()
        db.refresh(project)

        logger.info(
            f"Ingestion complete for {project.name}: {len(code_units)} units, "
            f"{len(edges)} edges, {len(report_chunks)} report chunks."
        )
        return project

    except Exception as e:
        logger.error(f"Ingestion failed for project {project_id}: {e}")
        db.rollback()
        project.status = "failed"
        db.commit()
        raise e
    finally:
        if should_close:
            db.close()
