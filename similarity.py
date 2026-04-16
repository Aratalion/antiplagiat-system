from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import List, Dict, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import (
    DEFAULT_EMBEDDING_MODEL,
    LEXICAL_THRESHOLD,
    SEMANTIC_THRESHOLD,
    SHINGLE_THRESHOLD,
    TOP_K_CANDIDATES,
)
from .text_utils import shingle_set, jaccard

try:
    from sentence_transformers import SentenceTransformer
except Exception:
    SentenceTransformer = None

@dataclass
class Candidate:
    source_segment: Dict
    lexical_score: float
    shingle_score: float
    semantic_score: Optional[float]
    combined_score: float
    risk_level: str

@lru_cache(maxsize=1)
def get_model():
    if SentenceTransformer is None:
        return None
    try:
        return SentenceTransformer(DEFAULT_EMBEDDING_MODEL)
    except Exception:
        return None

def _similarity_matrix(texts_a: List[str], texts_b: List[str], analyzer: str, ngram_range: tuple[int, int]):
    vectorizer = TfidfVectorizer(analyzer=analyzer, ngram_range=ngram_range, min_df=1)
    matrix = vectorizer.fit_transform(texts_b + texts_a)
    b_mat = matrix[: len(texts_b)]
    a_mat = matrix[len(texts_b):]
    return cosine_similarity(a_mat, b_mat)

def lexical_candidates(query_segments: List[Dict], corpus_segments: List[Dict]) -> List[List[Dict]]:
    if not corpus_segments:
        return [[] for _ in query_segments]

    corpus_texts = [s["normalized_text"] for s in corpus_segments]
    query_texts = [s["normalized_text"] for s in query_segments]

    word_sims = _similarity_matrix(query_texts, corpus_texts, analyzer="word", ngram_range=(1, 2))
    char_sims = _similarity_matrix(query_texts, corpus_texts, analyzer="char_wb", ngram_range=(3, 5))
    sims = (0.55 * word_sims) + (0.45 * char_sims)

    results = []
    for row in sims:
        top_idx = np.argsort(row)[::-1][:TOP_K_CANDIDATES]
        result_row = []
        for idx in top_idx:
            result_row.append({"segment": corpus_segments[int(idx)], "lexical_score": float(row[idx])})
        results.append(result_row)
    return results

def semantic_scores(query_text: str, candidate_texts: List[str]) -> List[Optional[float]]:
    model = get_model()
    if model is None or not candidate_texts:
        return [None for _ in candidate_texts]
    embeddings = model.encode([query_text] + candidate_texts, normalize_embeddings=True)
    query_vec = embeddings[0]
    cand_vecs = embeddings[1:]
    sims = np.matmul(cand_vecs, query_vec)
    return [float(v) for v in sims]

def combine_scores(lexical: float, shingle: float, semantic: Optional[float]) -> tuple[float, str]:
    sem = semantic if semantic is not None else 0.0
    combined = (0.5 * lexical) + (0.25 * shingle) + (0.25 * sem)

    if shingle >= 0.50 or lexical >= 0.78 or sem >= 0.88:
        return combined, "high"
    if shingle >= SHINGLE_THRESHOLD or lexical >= 0.42 or sem >= SEMANTIC_THRESHOLD:
        return combined, "medium"
    if lexical >= LEXICAL_THRESHOLD:
        return combined, "low"
    return combined, "none"

def find_best_matches(query_segments: List[Dict], corpus_segments: List[Dict]) -> List[Optional[Candidate]]:
    candidate_rows = lexical_candidates(query_segments, corpus_segments)
    results: List[Optional[Candidate]] = []

    for q_seg, candidates in zip(query_segments, candidate_rows):
        if not candidates:
            results.append(None)
            continue

        cand_texts = [c["segment"]["normalized_text"] for c in candidates]
        sem_scores = semantic_scores(q_seg["normalized_text"], cand_texts)
        q_shingles = shingle_set(q_seg["normalized_text"])

        best: Optional[Candidate] = None
        for c, sem in zip(candidates, sem_scores):
            segment = c["segment"]
            lexical = c["lexical_score"]
            shingle = jaccard(q_shingles, shingle_set(segment["normalized_text"]))
            combined, risk = combine_scores(lexical, shingle, sem)

            cand = Candidate(
                source_segment=segment,
                lexical_score=lexical,
                shingle_score=shingle,
                semantic_score=sem,
                combined_score=combined,
                risk_level=risk,
            )
            if best is None or cand.combined_score > best.combined_score:
                best = cand

        results.append(best)
    return results
