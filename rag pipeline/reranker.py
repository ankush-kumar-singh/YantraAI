from sentence_transformers import CrossEncoder

from config import (
    RERANKER_MODEL,
    RERANK_SCORE_THRESHOLD,
    RERANK_TOP_N,
)


# ============================================================
# MODEL
# ============================================================

reranker = CrossEncoder(
    RERANKER_MODEL,
    max_length=512,
)


# ============================================================
# RERANK
# ============================================================

def rerank_documents(
    query,
    documents,
    top_n=RERANK_TOP_N,
):

    if not documents:
        return []

    pairs = []

    for document in documents:

        text = document.get(
            "text",
            document.get("document", "")
        )

        pairs.append(
            [
                query,
                text,
            ]
        )

    scores = reranker.predict(
        pairs
    )

    ranked = []

    for document, score in zip(
        documents,
        scores
    ):

        score = float(score)

        if score < RERANK_SCORE_THRESHOLD:
            continue

        item = dict(document)

        item["rerank_score"] = score

        ranked.append(item)

    ranked.sort(
        key=lambda x: x["rerank_score"],
        reverse=True
    )

    return ranked[:top_n]