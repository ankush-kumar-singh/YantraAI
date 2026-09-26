import base64
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from config import DOCUMENTS_FOLDER

from ingestion import (
    VALID_CATEGORIES,
    delete_document,
    get_document_count,
    ingest_document,
    list_documents,
    list_documents_by_department,
)

from retrieval import (
    normalize_role,
    retrieve_documents,
)

from reranker import rerank_documents


# ============================================================
# APP
# ============================================================

app = FastAPI(
    title="YantraAI RAG",
    version="5.0",
)


# ============================================================
# REQUEST MODELS
# ============================================================

class QueryRequest(BaseModel):
    # Supports both:
    #   user_role
    #   department
    #
    # Java currently sends "department"

    user_role: str | None = None
    department: str | None = None
    base64_query: str

    def get_role(self):

        role = (
            self.user_role
            or self.department
        )

        if not role:
            raise ValueError(
                "Either user_role or department is required."
            )

        return role


class UploadRequest(BaseModel):
    # Supports both:
    #   user_role
    #   department
    #
    # Java currently sends "department"

    user_role: str | None = None
    department: str | None = None
    document_id: str
    base64_content: str

    def get_role(self):

        role = (
            self.user_role
            or self.department
        )

        if not role:
            raise ValueError(
                "Either user_role or department is required."
            )

        return role


class DeleteRequest(BaseModel):
    # Supports both:
    #   user_role
    #   department

    user_role: str | None = None
    department: str | None = None
    document_id: str

    def get_role(self):

        role = (
            self.user_role
            or self.department
        )

        if not role:
            raise ValueError(
                "Either user_role or department is required."
            )

        return role


# ============================================================
# DEBUG REQUEST LOGGER
# ============================================================

async def log_request(
    request: Request,
    endpoint: str
):

    print("\n" + "=" * 80)

    print(
        f"📥 INCOMING {endpoint} REQUEST"
    )

    print("=" * 80)

    print("\nMETHOD:")

    print(
        request.method
    )

    print("\nURL:")

    print(
        str(request.url)
    )

    print("\nCLIENT:")

    print(
        request.client
    )

    print("\nHEADERS:")

    print(
        dict(request.headers)
    )

    raw_body = await request.body()

    print("\nRAW BODY:")

    print(
        raw_body.decode(
            "utf-8",
            errors="replace"
        )
    )

    print("\nRAW BODY LENGTH:")

    print(
        len(raw_body)
    )

    print("=" * 80 + "\n")


# ============================================================
# BASE64 HELPERS
# ============================================================

def decode_base64(data):

    try:

        return base64.b64decode(
            data,
            validate=True
        )

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid Base64 data."
        )


def encode_base64(data):

    return base64.b64encode(
        data
    ).decode("utf-8")


# ============================================================
# QUERY DECODE
# ============================================================

def decode_query(base64_query):

    raw = decode_base64(
        base64_query
    )

    try:

        return raw.decode(
            "utf-8"
        )

    except UnicodeDecodeError:

        raise HTTPException(
            status_code=400,
            detail="Query must be UTF-8 text."
        )


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "ok",
        "service": "YantraAI Distributed RAG",
        "version": "5.0",
        "database_count": get_document_count(),
    }


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "service": "YantraAI RAG",
        "status": "running",
    }


# ============================================================
# DOCUMENT LIST
# /rag/documents
# ============================================================

@app.get("/rag/documents")
def rag_documents():

    return {
        "documents": list_documents()
    }


# ============================================================
# DEPARTMENT DOCUMENT LIST
# /admin/rag/documents/{department}
# ============================================================

@app.get(
    "/admin/rag/documents/{department}"
)
def admin_department_documents(
    department: str
):

    try:

        documents = list_documents_by_department(
            department
        )

        return {
            "documents": documents
        }

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


# ============================================================
# QUERY
# /query
#
# ACCEPTED REQUEST:
#
# {
#     "user_role": "admin",
#     "base64_query": "base64 data"
# }
#
# OR:
#
# {
#     "department": "ADMIN",
#     "base64_query": "base64 data"
# }
# ============================================================

@app.post("/query")
async def query_rag(
    request: Request
):

    # --------------------------------------------------------
    # LOG EXACT INCOMING REQUEST
    # --------------------------------------------------------

    await log_request(
        request,
        "/query"
    )

    try:

        # ----------------------------------------------------
        # READ JSON
        # ----------------------------------------------------

        try:

            data = await request.json()

        except Exception:

            raise HTTPException(
                status_code=400,
                detail="Request body must contain valid JSON."
            )

        print("PARSED JSON:")

        print(data)

        # ----------------------------------------------------
        # VALIDATE REQUEST
        # ----------------------------------------------------

        try:

            request_data = QueryRequest(
                **data
            )

        except Exception as e:

            print(
                "\n❌ QUERY REQUEST VALIDATION ERROR:"
            )

            print(
                str(e)
            )

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        print(
            "\nVALIDATED QUERY REQUEST:"
        )

        print(
            {
                "user_role": request_data.user_role,
                "department": request_data.department,
                "base64_query": request_data.base64_query,
            }
        )

        # ----------------------------------------------------
        # ROLE
        # ----------------------------------------------------

        try:

            raw_role = request_data.get_role()

        except ValueError as e:

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        role = normalize_role(
            raw_role
        )

        print(
            "\nNORMALIZED ROLE:"
        )

        print(
            role
        )

        # ----------------------------------------------------
        # DECODE QUERY
        # ----------------------------------------------------

        query = decode_query(
            request_data.base64_query
        )

        print(
            "\nDECODED QUERY:"
        )

        print(
            query
        )

        if not query.strip():

            raise HTTPException(
                status_code=400,
                detail="Query cannot be empty."
            )

        # ----------------------------------------------------
        # RETRIEVAL
        # ----------------------------------------------------

        retrieved = retrieve_documents(
            query=query,
            role=role,
        )

        print(
            "\nRETRIEVED DOCUMENTS:"
        )

        print(
            len(retrieved)
        )

        # ----------------------------------------------------
        # RERANK
        # ----------------------------------------------------

        reranked = rerank_documents(
            query=query,
            documents=retrieved,
        )

        print(
            "\nRERANKED DOCUMENTS:"
        )

        print(
            len(reranked)
        )

        # ----------------------------------------------------
        # CENTRAL CONTRACT
        #
        # ONLY CHUNKS ARE RETURNED.
        # NO MODEL GENERATION HERE.
        # ----------------------------------------------------

        chunks = []

        for item in reranked:

            text = item.get(
                "text",
                ""
            )

            if not text:
                continue

            chunks.append(
                {
                    "base64_data": encode_base64(
                        text.encode("utf-8")
                    )
                }
            )

        print(
            "\nRETURNING CHUNKS:"
        )

        print(
            len(chunks)
        )

        return {
            "error": False,
            "chunks": chunks,
        }

    except HTTPException:

        raise

    except Exception as e:

        print(
            "\n❌ RAG QUERY ERROR:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail="RAG query failed."
        )


# ============================================================
# DETECT MIME TYPE
# ============================================================

def detect_file_type(data):

    # --------------------------------------------------------
    # PDF MAGIC BYTES
    # --------------------------------------------------------

    if data.startswith(
        b"%PDF"
    ):

        return (
            "application/pdf",
            ".pdf"
        )

    # --------------------------------------------------------
    # UTF-8 TEXT
    #
    # Java currently sends:
    #
    # content.getBytes(StandardCharsets.UTF_8)
    #
    # Therefore the decoded bytes are plain UTF-8 text.
    # --------------------------------------------------------

    try:

        text = data.decode(
            "utf-8"
        )

        if text.strip():

            return (
                "text/plain",
                ".txt"
            )

    except UnicodeDecodeError:

        pass

    # --------------------------------------------------------
    # UNKNOWN
    # --------------------------------------------------------

    return (
        "application/octet-stream",
        ""
    )


# ============================================================
# UPLOAD
# /upload
#
# ACCEPTED REQUEST FROM CURRENT JAVA:
#
# {
#     "department": "ADMIN",
#     "document_id": "example",
#     "base64_content": "base64 text"
# }
#
# ALSO ACCEPTS:
#
# {
#     "user_role": "admin",
#     "document_id": "example",
#     "base64_content": "base64 text"
# }
# ============================================================

@app.post("/upload")
async def upload_document(
    request: Request
):

    # --------------------------------------------------------
    # LOG EXACT INCOMING REQUEST
    # --------------------------------------------------------

    await log_request(
        request,
        "/upload"
    )

    try:

        # ----------------------------------------------------
        # READ JSON
        # ----------------------------------------------------

        try:

            data = await request.json()

        except Exception:

            raise HTTPException(
                status_code=400,
                detail="Request body must contain valid JSON."
            )

        print(
            "PARSED JSON:"
        )

        print(
            data
        )

        # ----------------------------------------------------
        # VALIDATE REQUEST
        # ----------------------------------------------------

        try:

            request_data = UploadRequest(
                **data
            )

        except Exception as e:

            print(
                "\n❌ UPLOAD REQUEST VALIDATION ERROR:"
            )

            print(
                str(e)
            )

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        print(
            "\nVALIDATED UPLOAD REQUEST:"
        )

        print(
            {
                "user_role": request_data.user_role,
                "department": request_data.department,
                "document_id": request_data.document_id,
                "base64_content_length": len(
                    request_data.base64_content
                ),
            }
        )

        # ----------------------------------------------------
        # ROLE
        # ----------------------------------------------------

        try:

            raw_role = request_data.get_role()

        except ValueError as e:

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        role = normalize_role(
            raw_role
        )

        print(
            "\nNORMALIZED ROLE:"
        )

        print(
            role
        )

        # ----------------------------------------------------
        # DECODE
        # ----------------------------------------------------

        file_data = decode_base64(
            request_data.base64_content
        )

        print(
            "\nDECODED FILE SIZE:"
        )

        print(
            len(file_data),
            "bytes"
        )

        if not file_data:

            raise HTTPException(
                status_code=400,
                detail="Empty document."
            )

        # ----------------------------------------------------
        # DETECT FILE
        # ----------------------------------------------------

        mime_type, extension = detect_file_type(
            file_data
        )

        print(
            "\nDETECTED FILE:"
        )

        print(
            "MIME:",
            mime_type
        )

        print(
            "Extension:",
            extension
        )

        # ----------------------------------------------------
        # ALLOWED TYPES
        # ----------------------------------------------------

        if mime_type not in {
            "application/pdf",
            "text/plain",
        }:

            raise HTTPException(
                status_code=400,
                detail="Unsupported document type."
            )

        # ----------------------------------------------------
        # CATEGORY
        # ----------------------------------------------------

        if role == "technical":

            category = "technical"

        elif role == "onsite":

            category = "onsite"

        else:

            category = "common"

        print(
            "\nDOCUMENT CATEGORY:"
        )

        print(
            category
        )

        # ----------------------------------------------------
        # SAFE DOCUMENT ID
        # ----------------------------------------------------

        safe_id = "".join(
            c
            if c.isalnum() or c in "-_"
            else "_"
            for c in request_data.document_id
        )

        if not safe_id:

            raise HTTPException(
                status_code=400,
                detail="Invalid document_id."
            )

        filename = (
            f"{safe_id}{extension}"
        )

        file_path = (
            DOCUMENTS_FOLDER / filename
        )

        print(
            "\nDOCUMENT PATH:"
        )

        print(
            file_path
        )

        # ----------------------------------------------------
        # ENSURE DIRECTORY EXISTS
        # ----------------------------------------------------

        DOCUMENTS_FOLDER.mkdir(
            parents=True,
            exist_ok=True
        )

        # ----------------------------------------------------
        # WRITE FILE
        # ----------------------------------------------------

        file_path.write_bytes(
            file_data
        )

        print(
            "\nDOCUMENT SAVED SUCCESSFULLY."
        )

        # ----------------------------------------------------
        # INGEST
        # ----------------------------------------------------

        result = ingest_document(
            file_path=file_path,
            document_id=request_data.document_id,
            category=category,
        )

        print(
            "\nINGEST RESULT:"
        )

        print(
            result
        )

        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return {
            "error": False
        }

    except HTTPException:

        raise

    except Exception as e:

        print(
            "\n❌ RAG UPLOAD ERROR:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail="Document upload failed."
        )


# ============================================================
# DELETE
# /delete
#
# ACCEPTED:
#
# {
#     "user_role": "admin",
#     "document_id": "example"
# }
#
# OR:
#
# {
#     "department": "ADMIN",
#     "document_id": "example"
# }
# ============================================================

@app.post("/delete")
async def delete_rag_document(
    request: Request
):

    # --------------------------------------------------------
    # LOG EXACT INCOMING REQUEST
    # --------------------------------------------------------

    await log_request(
        request,
        "/delete"
    )

    try:

        # ----------------------------------------------------
        # READ JSON
        # ----------------------------------------------------

        try:

            data = await request.json()

        except Exception:

            raise HTTPException(
                status_code=400,
                detail="Request body must contain valid JSON."
            )

        print(
            "PARSED JSON:"
        )

        print(
            data
        )

        # ----------------------------------------------------
        # VALIDATE REQUEST
        # ----------------------------------------------------

        try:

            request_data = DeleteRequest(
                **data
            )

        except Exception as e:

            print(
                "\n❌ DELETE REQUEST VALIDATION ERROR:"
            )

            print(
                str(e)
            )

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        print(
            "\nVALIDATED DELETE REQUEST:"
        )

        print(
            {
                "user_role": request_data.user_role,
                "department": request_data.department,
                "document_id": request_data.document_id,
            }
        )

        # ----------------------------------------------------
        # ROLE
        # ----------------------------------------------------

        try:

            raw_role = request_data.get_role()

        except ValueError as e:

            raise HTTPException(
                status_code=422,
                detail=str(e)
            )

        role = normalize_role(
            raw_role
        )

        print(
            "\nNORMALIZED ROLE:"
        )

        print(
            role
        )

        # ----------------------------------------------------
        # ONLY ADMIN CAN DELETE
        # ----------------------------------------------------

        if role != "admin":

            raise HTTPException(
                status_code=403,
                detail="Only admin can delete documents."
            )

        # ----------------------------------------------------
        # DELETE
        # ----------------------------------------------------

        deleted_count = delete_document(
            request_data.document_id
        )

        print(
            "\nDOCUMENT DELETED:"
        )

        print(
            request_data.document_id
        )

        print(
            "CHUNKS DELETED:"
        )

        print(
            deleted_count
        )

        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return {
            "error": False
        }

    except HTTPException:

        raise

    except Exception as e:

        print(
            "\n❌ RAG DELETE ERROR:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail="Document deletion failed."
        )


# ============================================================
# SERVER
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
    )