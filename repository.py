import json
from typing import List, Dict, Any

from .database import get_conn

def create_document(filename: str, original_path: str, text_length: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO documents(filename, original_path, text_length) VALUES (?, ?, ?)",
            (filename, original_path, text_length),
        )
        return cur.lastrowid

def insert_segments(document_id: int, segments: List[Dict[str, Any]]) -> None:
    with get_conn() as conn:
        conn.executemany(
            '''
            INSERT INTO segments(document_id, segment_index, start_word, end_word, text, normalized_text)
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            [
                (
                    document_id,
                    s["segment_index"],
                    s["start_word"],
                    s["end_word"],
                    s["text"],
                    s["normalized_text"],
                )
                for s in segments
            ],
        )

def get_all_segments() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            '''
            SELECT s.id, s.document_id, s.segment_index, s.start_word, s.end_word,
                   s.text, s.normalized_text, d.filename
            FROM segments s
            JOIN documents d ON d.id = s.document_id
            ORDER BY s.id
            '''
        ).fetchall()
        return [dict(r) for r in rows]

def create_report(filename: str, originality_percent: float, suspicious_percent: float, html_path: str, payload: dict) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            '''
            INSERT INTO reports(filename, originality_percent, suspicious_percent, html_path, json_payload)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (filename, originality_percent, suspicious_percent, html_path, json.dumps(payload, ensure_ascii=False)),
        )
        return cur.lastrowid

def get_report(report_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        return dict(row) if row else None

def document_count() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM documents").fetchone()
        return int(row["cnt"])

def segment_count() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM segments").fetchone()
        return int(row["cnt"])

def report_count() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM reports").fetchone()
        return int(row["cnt"])

def list_recent_documents(limit: int = 10) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            '''
            SELECT d.id, d.filename, d.text_length, d.created_at, COUNT(s.id) AS segments_count
            FROM documents d
            LEFT JOIN segments s ON s.document_id = d.id
            GROUP BY d.id, d.filename, d.text_length, d.created_at
            ORDER BY d.id DESC
            LIMIT ?
            ''',
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

def list_recent_reports(limit: int = 10) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            '''
            SELECT id, filename, originality_percent, suspicious_percent, created_at
            FROM reports
            ORDER BY id DESC
            LIMIT ?
            ''',
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
