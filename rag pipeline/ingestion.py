import hashlib
import math
import re
from pathlib import Path

import chromadb
from chromadb.api.types import Documents, Embeddings, EmbeddingFunction
from ollama import embed
from pypdf import PdfReader

from config import (
    CHROMA_PATH,
    COLLECTION_NAME,
    DOCUMENTS_FOLDER,
    EMBEDDING_MODEL,
    EXPECTED_EMBEDDING_DIMENSION,
    MAX_WORDS_PER_CHUNK,
)


# ============================================================
# ROLE / CATEGORY
# ============================================================

VALID_ROLES = {
    "admin",
    "technical",
    "onsite",
}

VALID_CATEGORIES = {
    "technical",
    "onsite",
    "common",
}


# ============================================================
# EMBEDDING FUNCTION
# ============================================================

def normalize_vector(vector):
    norm = math.sqrt(sum(x * x for x in vector))

    if norm == 0:
        return vector

    return [x / norm for x in vector]


class OllamaEmbeddingFunction(EmbeddingFunction):
    def __init__(self, model_name):
        self.model_name = model_name

    def __call__(self, input: Documents) -> Embeddings:

        response = embed(
            model=self.model_name,
            input=input,
        )

        embeddings = response["embeddings"]

        normalized = []

        for vector in embeddings:

            if len(vector) != EXPECTED_EMBEDDING_DIMENSION:
                raise ValueError(
                    f"Embedding dimension mismatch. "
                    f"Expected {EXPECTED_EMBEDDING_DIMENSION}, "
                    f"got {len(vector)}"
                )

            normalized.append(
                normalize_vector(vector)
            )

        return normalized


# ============================================================
# CHROMA
# ============================================================

embedding_function = OllamaEmbeddingFunction(
    EMBEDDING_MODEL
)

client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=embedding_function,
)


# ============================================================
# HELPERS
# ============================================================

def sanitize_filename(filename: str) -> str:
    filename = Path(filename).name

    filename = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        filename
    )

    return filename


def create_chunk_id(document_id, chunk_number):
    raw = f"{document_id}_{chunk_number}"

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:16]


def chunk_text(text, max_words=MAX_WORDS_PER_CHUNK):

    words = text.split()

    chunks = []

    for i in range(0, len(words), max_words):

        chunk = " ".join(
            words[i:i + max_words]
        ).strip()

        if chunk:
            chunks.append(chunk)

    return chunks


# ============================================================
# PDF EXTRACTION
# ============================================================

def extract_pdf_text(file_path):

    reader = PdfReader(str(file_path))

    pages = []

    for page_number, page in enumerate(
        reader.pages,
        start=1
    ):

        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""

        text = text.strip()

        if text:
            pages.append(
                {
                    "page": page_number,
                    "text": text,
                }
            )

    return pages


# ============================================================
# INGEST DOCUMENT
# ============================================================

def ingest_document(
    file_path,
    document_id,
    category,
):

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Document not found: {file_path}"
        )

    if category not in VALID_CATEGORIES:
        raise ValueError(
            f"Invalid category: {category}"
        )

    pages = extract_pdf_text(file_path)

    if not pages:
        raise ValueError(
            "No readable text found in document."
        )

    ids = []
    documents = []
    metadatas = []

    chunk_number = 0

    for page_data in pages:

        page_number = page_data["page"]
        text = page_data["text"]

        chunks = chunk_text(text)

        for chunk in chunks:

            chunk_number += 1

            chunk_id = create_chunk_id(
                document_id,
                chunk_number
            )

            ids.append(chunk_id)

            documents.append(chunk)

            metadatas.append(
                {
                    "filename": file_path.name,
                    "document_id": document_id,
                    "category": category,
                    "page": page_number,
                    "section": 0,
                    "chunk": chunk_number,
                }
            )

    if not documents:
        raise ValueError(
            "No chunks generated from document."
        )

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
    )

    return {
        "document_id": document_id,
        "filename": file_path.name,
        "category": category,
        "chunks": len(documents),
    }


# ============================================================
# LIST DOCUMENTS
# ============================================================

def list_documents():

    result = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in result["metadatas"]:

        document_id = metadata.get(
            "document_id"
        )

        if not document_id:
            continue

        if document_id not in documents:

            documents[document_id] = {
                "document_name": metadata.get(
                    "filename",
                    document_id
                ),
                "document_id": document_id,
                "mime_type": "application/pdf",
            }

    return list(documents.values())


# ============================================================
# LIST DOCUMENTS BY DEPARTMENT
# ============================================================

def list_documents_by_department(department):

    department = department.lower().strip()

    if department == "technical_department":
        allowed = {"technical", "common"}

    elif department == "onsite_department":
        allowed = {"onsite", "common"}

    elif department == "admin":
        allowed = {
            "technical",
            "onsite",
            "common",
        }

    else:
        raise ValueError(
            f"Invalid department: {department}"
        )

    result = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in result["metadatas"]:

        category = metadata.get(
            "category"
        )

        if category not in allowed:
            continue

        document_id = metadata.get(
            "document_id"
        )

        if not document_id:
            continue

        if document_id not in documents:

            documents[document_id] = {
                "document_name": metadata.get(
                    "filename",
                    document_id
                ),
                "document_id": document_id,
                "mime_type": "application/pdf",
            }

    return list(documents.values())


# ============================================================
# DELETE DOCUMENT
# ============================================================

def delete_document(document_id):

    result = collection.get(
        where={
            "document_id": document_id
        },
        include=["metadatas"]
    )

    ids = result["ids"]

    if ids:
        collection.delete(
            ids=ids
        )

    # Also remove physical file if present
    for file_path in DOCUMENTS_FOLDER.iterdir():

        if not file_path.is_file():
            continue

        if file_path.stem == document_id:
            try:
                file_path.unlink()
            except Exception:
                pass

    return len(ids)


# ============================================================
# COUNT
# ============================================================

def get_document_count():

    return collection.count()