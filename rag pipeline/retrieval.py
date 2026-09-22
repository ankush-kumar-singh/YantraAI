import math

import requests

from config import (
    DISTANCE_THRESHOLD,
    EMBEDDING_MODEL,
    EXPECTED_EMBEDDING_DIMENSION,
    OLLAMA_BASE_URL,
    ROLE_CATEGORY_ACCESS,
    TOP_K,
)

from ingestion import collection


# ============================================================
# ROLE NORMALIZATION
# ============================================================

ROLE_ALIASES = {
    "admin": "admin",

    "technical": "technical",
    "technical_department": "technical",

    "onsite": "onsite",
    "onsite_department": "onsite",
}


# ============================================================
# QUERY EMBEDDING
# ============================================================

def create_query_embedding(query):

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embeddings",
        json={
            "model": EMBEDDING_MODEL,
            "prompt": query,
        },
        timeout=120,
    )

    response.raise_for_status()

    embedding = response.json()["embedding"]

    if len(embedding) != EXPECTED_EMBEDDING_DIMENSION:
        raise ValueError(
            f"Query embedding dimension mismatch. "
            f"Expected {EXPECTED_EMBEDDING_DIMENSION}, "
            f"got {len(embedding)}"
        )

    # Normalize query vector
    norm = math.sqrt(
        sum(x * x for x in embedding)
    )

    if norm == 0:
        raise ValueError(
            "Query embedding has zero norm."
        )

    return [
        x / norm
        for x in embedding
    ]


# ============================================================
# ROLE NORMALIZATION
# ============================================================

def normalize_role(role):

    role = role.lower().strip()

    if role not in ROLE_ALIASES:
        raise ValueError(
            f"Invalid user role: {role}"
        )

    return ROLE_ALIASES[role]


# ============================================================
# RETRIEVE
# ============================================================

def retrieve_documents(
    query,
    role="admin",
    top_k=TOP_K,
    document_ids=None,
    category=None,
):

    role = normalize_role(role)

    allowed_categories = ROLE_CATEGORY_ACCESS[role]

    # --------------------------------------------------------
    # SECURITY: category must be accessible to role
    # --------------------------------------------------------

    if category:

        category = category.lower().strip()

        if category not in allowed_categories:
            return []

        allowed_categories = [category]

    # --------------------------------------------------------
    # WHERE FILTER
    # --------------------------------------------------------

    filters = []

    filters.append(
        {
            "category": {
                "$in": allowed_categories
            }
        }
    )

    if document_ids:

        filters.append(
            {
                "document_id": {
                    "$in": document_ids
                }
            }
        )

    if len(filters) == 1:
        where_filter = filters[0]

    else:
        where_filter = {
            "$and": filters
        }

    # --------------------------------------------------------
    # QUERY EMBEDDING
    # --------------------------------------------------------

    query_embedding = create_query_embedding(
        query
    )

    # --------------------------------------------------------
    # CHROMA SEARCH
    # --------------------------------------------------------

    result = collection.query(
        query_embeddings=[
            query_embedding
        ],
        n_results=top_k,
        where=where_filter,
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    retrieved = []

    documents = result.get(
        "documents",
        [[]]
    )[0]

    metadatas = result.get(
        "metadatas",
        [[]]
    )[0]

    distances = result.get(
        "distances",
        [[]]
    )[0]

    for text, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):

        if distance > DISTANCE_THRESHOLD:
            continue

        retrieved.append(
            {
                "text": text,
                "metadata": metadata,
                "distance": float(distance),
            }
        )

    return retrieved