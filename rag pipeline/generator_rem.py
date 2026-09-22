# ============================================================
# YantraAI - Remote Generator
# ============================================================

import os
import base64
import requests

from ollama import chat


# ============================================================
# CONFIG
# ============================================================

RAG_SERVER_URL = os.getenv(
    "YANTRAAI_RAG_URL",
    "http://100.87.210.43:8000"
)

REASONING_MODEL = os.getenv(
    "YANTRAAI_REASONING_MODEL",
    "qwen3:1.7b"
)

REQUEST_TIMEOUT = 120


# ============================================================
# CALL RAG
# ============================================================

def call_rag(
    query,
    user_role="technical",
    document_ids=None,
    category=None,
):

    encoded_query = base64.b64encode(
        query.encode("utf-8")
    ).decode("utf-8")

    payload = {

        "user_role":
            user_role,

        "base64_query":
            encoded_query,

        "document_ids":
            document_ids,

        "category":
            category,

        "top_k":
            10,

        "rerank_top_n":
            3,
    }

    response = requests.post(

        f"{RAG_SERVER_URL}/query",

        json=payload,

        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# DECODE RAG CHUNKS
# ============================================================

def decode_chunks(
    rag_result
):

    chunks = rag_result.get(
        "chunks",
        []
    )

    context_parts = []

    sources = []

    for index, chunk in enumerate(
        chunks,
        start=1
    ):

        encoded = chunk.get(
            "content_base64",
            ""
        )

        try:

            text = base64.b64decode(
                encoded
            ).decode(
                "utf-8"
            )

        except Exception:

            continue

        metadata = chunk.get(
            "metadata",
            {}
        )

        context_parts.append(

            f"""
SOURCE {index}

File:
{metadata.get("filename", "Unknown")}

Document ID:
{metadata.get("document_id", "Unknown")}

Category:
{metadata.get("category", "Unknown")}

Page:
{metadata.get("page", "Unknown")}

Section:
{metadata.get("section", "Unknown")}

Content:
{text}
"""
        )

        sources.append(
            metadata
        )

    return (
        "\n".join(context_parts),
        sources,
    )


# ============================================================
# GENERATE ANSWER
# ============================================================

def generate_answer(
    query,
    rag_result
):

    context, sources = decode_chunks(
        rag_result
    )

    if not context.strip():

        return {

            "answer":
                "I could not find this information "
                "in the provided documents.",

            "sources":
                sources,
        }

    prompt = f"""
You are YantraAI's reasoning and
answer-generation model.

The RAG system has already searched
and reranked the user's documents.

Use ONLY the retrieved context below
as factual information.

Do not use outside knowledge.

Do not invent facts.

Do not create unsupported examples.

If the context does not contain enough
information to answer the question, say:

I could not find this information in
the provided documents.

Answer directly and concisely.

You may summarize, combine and explain
the retrieved information.

============================================================
USER QUESTION
============================================================

{query}

============================================================
RETRIEVED DOCUMENT CONTEXT
============================================================

{context}

============================================================
FINAL ANSWER
============================================================
"""

    response = chat(

        model=REASONING_MODEL,

        messages=[

            {
                "role": "user",

                "content": prompt,
            }

        ],
    )

    answer = response[
        "message"
    ][
        "content"
    ].strip()

    return {

        "answer":
            answer,

        "sources":
            sources,
    }


# ============================================================
# HEALTH CHECK
# ============================================================

def check_rag_server():

    response = requests.get(

        f"{RAG_SERVER_URL}/health",

        timeout=5,
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 60)
    print("        YantraAI Remote Mode")
    print("=" * 60)

    print(
        "RAG Server :",
        RAG_SERVER_URL
    )

    print(
        "Reasoning  :",
        REASONING_MODEL
    )

    # --------------------------------------------------------
    # HEALTH
    # --------------------------------------------------------

    print()
    print(
        "Checking RAG connection..."
    )

    try:

        health = check_rag_server()

        print(
            "RAG Status : CONNECTED"
        )

        print(
            "RAG Chunks :",
            health.get(
                "database_count",
                "Unknown"
            )
        )

    except Exception as error:

        print(
            "RAG Status : NOT CONNECTED"
        )

        print(
            "Error:",
            error
        )

        return

    # --------------------------------------------------------
    # ROLE
    # --------------------------------------------------------

    user_role = input(
        "\nEnter user role "
        "(admin/technical/onsite): "
    ).strip().lower()

    role_aliases = {

        "administrator": "admin",

        "technical_department":
            "technical",

        "onsite_department":
            "onsite",
    }

    user_role = role_aliases.get(
        user_role,
        user_role
    )

    if user_role not in {
        "admin",
        "technical",
        "onsite",
    }:

        print(
            "Invalid role."
        )

        return

    # --------------------------------------------------------
    # CHAT LOOP
    # --------------------------------------------------------

    while True:

        query = input(
            "\nYou: "
        ).strip()

        if not query:

            continue

        if query.lower() in {
            "exit",
            "quit",
        }:

            print(
                "\nYantraAI: Goodbye!"
            )

            break

        try:

            # ------------------------------------------------
            # RAG
            # ------------------------------------------------

            print(
                "\n[1/3] Searching RAG..."
            )

            rag_result = call_rag(

                query=query,

                user_role=user_role,
            )

            if rag_result.get(
                "error"
            ):

                print(
                    "RAG Error:",
                    rag_result
                )

                continue

            # ------------------------------------------------
            # CONTEXT
            # ------------------------------------------------

            print(
                "[2/3] Context received."
            )

            # ------------------------------------------------
            # LLM
            # ------------------------------------------------

            print(
                "[3/3] Generating answer..."
            )

            result = generate_answer(

                query=query,

                rag_result=rag_result,
            )

            print()
            print(
                "YantraAI:"
            )

            print(
                result["answer"]
            )

            # ------------------------------------------------
            # SOURCES
            # ------------------------------------------------

            if result.get(
                "sources"
            ):

                print()
                print(
                    "Sources:"
                )

                for source in result[
                    "sources"
                ]:

                    print(
                        "-",
                        source.get(
                            "filename",
                            "Unknown"
                        ),
                        "| Page:",
                        source.get(
                            "page",
                            "Unknown"
                        )
                    )

        except Exception as error:

            print(
                "\nError:",
                error
            )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()