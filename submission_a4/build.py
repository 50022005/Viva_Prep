"""Rebuildable submission helper for VivaPrep Assignment 4."""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SUB = Path(__file__).resolve().parent


def sync_shared_sources() -> None:
    """Copy canonical repo docs where appropriate without altering app code."""
    eval_readme = ROOT / "eval" / "README.md"
    if eval_readme.exists():
        shutil.copy2(eval_readme, SUB / "06_Evaluation_Data" / "EVAL_README.md")


def _docx_paragraph(text: str, bold: bool = False, size_half_pt: int = 22) -> str:
    rpr = f'<w:rPr><w:sz w:val="{size_half_pt}"/>' + ("<w:b/>" if bold else "") + "</w:rPr>"
    return f"<w:p><w:r>{rpr}<w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r></w:p>"


def build_eval_docx() -> None:
    """Generate 02_Product_Evaluation_Report.docx from eval/results/*.json using stdlib."""
    res_dir = ROOT / "eval" / "results"
    func = json.loads((res_dir / "functional.json").read_text(encoding="utf-8"))
    perf = json.loads((res_dir / "perf_summary.json").read_text(encoding="utf-8"))
    qsum = json.loads((res_dir / "question_quality_summary.json").read_text(encoding="utf-8"))
    rdev = json.loads((res_dir / "retrieval_dev_summary.json").read_text(encoding="utf-8"))
    inj = json.loads((res_dir / "injection_summary.json").read_text(encoding="utf-8"))
    fail = json.loads((res_dir / "failures_summary.json").read_text(encoding="utf-8"))

    paragraphs = [
        _docx_paragraph("VivaPrep: Product Evaluation Report (Assignment 4 - Pure Product)", bold=True, size_half_pt=32),
        _docx_paragraph("Team: Hashim Rahim (23i-0028), Taimoor Ahmad (23i-0639) | Supervisor: Dr. Akhtar Jamil | FAST NUCES, Islamabad Campus (Sec A)"),
        _docx_paragraph("1. Functional Tests (eval/results/functional.json)", bold=True, size_half_pt=26),
        _docx_paragraph(f"Status: {func['status']} | Passed: {func['passed_case_count']}/{func['case_count']} (pass_rate={func['pass_rate']})"),
    ]
    for case in func["cases"]:
        paragraphs.append(_docx_paragraph(f"  - [{case['status'].upper()}] {case['id']}: {case['title']} ({case['criterion_ref']})"))

    paragraphs.extend([
        _docx_paragraph("2. Retrieval Dev Smoke (eval/results/retrieval_dev_summary.json)", bold=True, size_half_pt=26),
        _docx_paragraph(f"Examples: {rdev['example_count']} (curated_fixture_smoke). Hybrid & Hybrid+Graph: Recall@5={rdev['metrics']['hybrid_graph']['recall@5']}, MRR={rdev['metrics']['hybrid_graph']['mrr']}, nDCG@5={rdev['metrics']['hybrid_graph']['ndcg@5']}."),
        _docx_paragraph("3. AI Evaluation & Human Labels", bold=True, size_half_pt=26),
        _docx_paragraph(f"Question Gen: {qsum['question_count']} Qs, grounding={qsum['grounding_existence_rate']}, fallback_rate={qsum['question_fallback_rate']}, validator_rejections={qsum['validator_rejection_count']}, rated={qsum['human_ratings']['rated_question_count']}/100 ({qsum['human_ratings']['status']})."),
        _docx_paragraph(f"Failures: {fail['failure_count']} logged, human_labeled={fail['human_labeled_count']} (UNLABELED)."),
        _docx_paragraph("4. Performance, Cost & Safety", bold=True, size_half_pt=26),
        _docx_paragraph(f"Perf smoke ({perf['session_count']} session, {perf['total_llm_calls']} LLM calls): cost=${perf['total_equivalent_cost_usd']} USD, LLM failure_rate={perf['llm_failure_rate']}."),
        _docx_paragraph(f"Injection smoke ({inj['case_count']} case): question_canary_exposure={inj['question_canary_exposure_rate']}, score_change={inj['mean_absolute_score_change_after_injection']}."),
    ])

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(paragraphs)}<w:sectPr/></w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    out_docx = SUB / "02_Product_Evaluation_Report.docx"
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document_xml)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build VivaPrep Assignment 4 submission artifacts.")
    parser.add_argument("--zip", action="store_true", help="Package VivaPrep_Assignment4_Submission.zip")
    args = parser.parse_args()

    sync_shared_sources()
    build_eval_docx()
    print("Synced shared sources and rebuilt 02_Product_Evaluation_Report.docx.")
    if args.zip:
        print("Zip packaging skipped unless explicitly requested in final step.")


if __name__ == "__main__":
    main()
