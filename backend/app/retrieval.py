from __future__ import annotations

import math
import re
from collections import Counter

from app.config import AI_SDK_AVAILABLE, OPENAI_API_KEY, OPENAI_EMBEDDING_MODEL

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "into", "is", "it", "of", "on", "or", "that", "the", "to",
    "using", "with", "work", "working", "experience", "ability", "knowledge",
}


def split_evidence(profile: str, max_chunks: int = 24) -> list[dict[str, str]]:
    blocks = [part.strip(" •\t-\r") for part in re.split(r"\n+", profile) if part.strip()]
    sentences: list[str] = []
    for block in blocks:
        if len(block) <= 520:
            sentences.append(block)
            continue
        sentences.extend(
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+", block)
            if sentence.strip()
        )

    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) > 520 and current:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return [{"id": f"E{index + 1}", "text": text} for index, text in enumerate(chunks[:max_chunks])]


def terms(text: str) -> list[str]:
    return [
        token.lower()
        for token in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]*", text)
        if token.lower() not in STOP_WORDS and len(token) > 1
    ]


def lexical_scores(query: str, passages: list[str]) -> list[float]:
    query_terms = terms(query)
    passage_terms = [terms(passage) for passage in passages]
    document_frequency = Counter(
        term for doc in passage_terms for term in set(doc)
    )
    query_counts = Counter(query_terms)
    query_vector: dict[str, float] = {}
    total_docs = max(len(passages), 1)
    for term, count in query_counts.items():
        inverse_frequency = math.log(1 + total_docs / (1 + document_frequency[term]))
        query_vector[term] = (1 + math.log(count)) * inverse_frequency
    query_norm = math.sqrt(sum(weight * weight for weight in query_vector.values())) or 1

    scores: list[float] = []
    for doc in passage_terms:
        counts = Counter(doc)
        vector = {
            term: (1 + math.log(count)) * math.log(1 + total_docs / (1 + document_frequency[term]))
            for term, count in counts.items()
            if term in query_vector
        }
        norm = math.sqrt(sum(weight * weight for weight in vector.values())) or 1
        dot = sum(query_vector[term] * weight for term, weight in vector.items())
        scores.append(dot / (query_norm * norm))
    return scores


def cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1
    right_norm = math.sqrt(sum(b * b for b in right)) or 1
    return dot / (left_norm * right_norm)


async def retrieve_for_requirements(
    requirements: list[dict[str, str]], evidence: list[dict[str, str]]
) -> tuple[dict[str, list[dict]], str]:
    if not evidence:
        return {item["id"]: [] for item in requirements}, "keyword"

    if OPENAI_API_KEY and AI_SDK_AVAILABLE:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        inputs = [item["text"] for item in requirements] + [item["text"] for item in evidence]
        try:
            response = await client.embeddings.create(
                model=OPENAI_EMBEDDING_MODEL,
                input=inputs,
                encoding_format="float",
            )
            vectors = [row.embedding for row in sorted(response.data, key=lambda row: row.index)]
            requirement_vectors = vectors[: len(requirements)]
            evidence_vectors = vectors[len(requirements) :]
            retrieved = {}
            for index, requirement in enumerate(requirements):
                ranked = sorted(
                    zip(evidence, evidence_vectors),
                    key=lambda pair: cosine(requirement_vectors[index], pair[1]),
                    reverse=True,
                )[:4]
                retrieved[requirement["id"]] = [item for item, _ in ranked]
            return retrieved, "openai_embeddings"
        except Exception:
            # Keep the app usable if embeddings are unavailable; the API reports
            # the local assessment mode if the model call also cannot run.
            pass

    retrieved = {}
    passages = [item["text"] for item in evidence]
    for requirement in requirements:
        scores = lexical_scores(requirement["text"], passages)
        ranked = sorted(zip(evidence, scores), key=lambda pair: pair[1], reverse=True)[:4]
        retrieved[requirement["id"]] = [item for item, _ in ranked if _ > 0]
    return retrieved, "tfidf"

