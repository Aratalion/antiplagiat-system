import re
from pathlib import Path
from typing import List, Dict
from pypdf import PdfReader
from docx import Document

CYR_LAT_RE = re.compile(r"[^\w\s-]+", re.UNICODE)
MULTISPACE_RE = re.compile(r"\s+")

def extract_text_from_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".docx":
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n".join(pages)
    raise ValueError(f"Unsupported file type: {suffix}")

def normalize_text(text: str) -> str:
    text = text.lower().replace("ё", "е")
    text = CYR_LAT_RE.sub(" ", text)
    text = MULTISPACE_RE.sub(" ", text).strip()
    return text

def word_tokens(text: str) -> List[str]:
    return normalize_text(text).split()

def segment_text(text: str, size_words: int, overlap_words: int) -> List[Dict]:
    tokens = text.split()
    if not tokens:
        return []
    step = max(1, size_words - overlap_words)
    result = []
    index = 0
    for start in range(0, len(tokens), step):
        end = min(len(tokens), start + size_words)
        chunk = " ".join(tokens[start:end]).strip()
        if len(chunk.split()) < max(25, size_words // 4):
            continue
        result.append(
            {
                "segment_index": index,
                "start_word": start,
                "end_word": end,
                "text": chunk,
                "normalized_text": normalize_text(chunk),
            }
        )
        index += 1
        if end >= len(tokens):
            break
    return result

def shingle_set(text: str, k: int = 5) -> set[str]:
    tokens = word_tokens(text)
    if len(tokens) < k:
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i:i+k]) for i in range(len(tokens)-k+1)}

def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)
