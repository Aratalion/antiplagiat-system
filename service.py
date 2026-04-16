from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List

from .config import SEGMENT_OVERLAP_WORDS, SEGMENT_SIZE_WORDS, UPLOADS_DIR
from .repository import (
    create_document,
    insert_segments,
    get_all_segments,
    create_report,
    get_report,
    document_count,
)
from .reporting import render_report
from .similarity import find_best_matches
from .text_utils import extract_text_from_file, normalize_text, segment_text

ALLOWED_SUFFIXES = {".txt", ".docx", ".pdf"}

def save_upload_bytes(filename: str, data: bytes) -> Path:
    path = UPLOADS_DIR / filename
    path.write_bytes(data)
    return path

def ingest_document(filename: str, path: Path) -> Dict[str, Any]:
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Поддерживаются только .txt, .docx и .pdf")

    raw_text = extract_text_from_file(path)
    normalized = normalize_text(raw_text)
    if len(normalized.split()) < 30:
        raise ValueError("Документ слишком короткий для индексации")

    segments = segment_text(normalized, SEGMENT_SIZE_WORDS, SEGMENT_OVERLAP_WORDS)
    doc_id = create_document(filename=filename, original_path=str(path), text_length=len(normalized))
    insert_segments(doc_id, segments)

    return {
        "document_id": doc_id,
        "filename": filename,
        "segments_indexed": len(segments),
        "document_count": document_count(),
    }

def check_document(filename: str, path: Path, base_url: str) -> Dict[str, Any]:
    raw_text = extract_text_from_file(path)
    normalized = normalize_text(raw_text)
    query_segments = segment_text(normalized, SEGMENT_SIZE_WORDS, SEGMENT_OVERLAP_WORDS)
    if not query_segments:
        raise ValueError("Документ слишком короткий для проверки")

    corpus_segments = get_all_segments()
    best_matches = find_best_matches(query_segments, corpus_segments)

    suspicious_segments = 0
    suspicious_weight = 0.0
    risk_weights = {"low": 0.35, "medium": 0.7, "high": 1.0}
    matches_payload: List[Dict[str, Any]] = []
    for q_seg, match in zip(query_segments, best_matches):
        if match is None or match.risk_level == "none":
            continue
        suspicious_segments += 1
        suspicious_weight += risk_weights.get(match.risk_level, 0.0)
        matches_payload.append(
            {
                "suspicious_text": q_seg["text"],
                "source_document_id": match.source_segment["document_id"],
                "source_filename": match.source_segment["filename"],
                "source_text": match.source_segment["text"],
                "lexical_score": round(match.lexical_score, 4),
                "shingle_score": round(match.shingle_score, 4),
                "semantic_score": round(match.semantic_score, 4) if match.semantic_score is not None else None,
                "combined_score": round(match.combined_score, 4),
                "risk_level": match.risk_level,
                "segment_index": q_seg["segment_index"],
            }
        )

    total_segments = len(query_segments)
    suspicious_percent = round((suspicious_weight / total_segments) * 100, 2)
    originality_percent = round(max(0.0, 100 - suspicious_percent), 2)

    payload = {
        "filename": filename,
        "originality_percent": originality_percent,
        "suspicious_percent": suspicious_percent,
        "total_segments": total_segments,
        "suspicious_segments": suspicious_segments,
        "matches": matches_payload,
    }

    temp_report_id = create_report(
        filename=filename,
        originality_percent=originality_percent,
        suspicious_percent=suspicious_percent,
        html_path="pending",
        payload=payload,
    )
    html_path = render_report(temp_report_id, {"report_id": temp_report_id, **payload})

    from .database import get_conn
    with get_conn() as conn:
        conn.execute("UPDATE reports SET html_path = ? WHERE id = ?", (html_path, temp_report_id))

    return {
        "report_id": temp_report_id,
        **payload,
        "report_url": f"{base_url.rstrip('/')}/reports/{temp_report_id}",
    }

def load_report_payload(report_id: int) -> Dict[str, Any] | None:
    row = get_report(report_id)
    if not row:
        return None
    payload = json.loads(row["json_payload"])
    payload["report_id"] = row["id"]
    payload["html_path"] = row["html_path"]
    return payload
