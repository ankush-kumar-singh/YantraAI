# ============================================================
# YantraAI - Chat Memory
# Dynamic Chat-Based Conversation Memory
# ============================================================

from collections import defaultdict


# ============================================================
# MEMORY STORAGE
# ============================================================

# {
#     "CHAT001": [
#         {"role": "user", "content": "..."},
#         {"role": "assistant", "content": "..."}
#     ]
# }

conversation_memory = defaultdict(list)


# Maximum number of messages retained per chat.
# 10 messages = approximately 5 user/assistant turns.
MAX_MESSAGES_PER_CHAT = 10


# ============================================================
# ADD MESSAGE
# ============================================================

def add_message(chat_id, role, content):

    if not chat_id:
        return

    if not content:
        return

    content = str(content).strip()

    if not content:
        return

    conversation_memory[chat_id].append({

        "role": role,

        "content": content

    })

    # Keep only recent messages
    if len(conversation_memory[chat_id]) > MAX_MESSAGES_PER_CHAT:

        conversation_memory[chat_id] = (
            conversation_memory[chat_id]
            [-MAX_MESSAGES_PER_CHAT:]
        )


# ============================================================
# ADD USER MESSAGE
# ============================================================

def add_user_message(chat_id, message):

    add_message(
        chat_id,
        "user",
        message
    )


# ============================================================
# ADD ASSISTANT MESSAGE
# ============================================================

def add_assistant_message(chat_id, message):

    add_message(
        chat_id,
        "assistant",
        message
    )


# ============================================================
# GET MEMORY
# ============================================================

def get_memory(chat_id):

    if not chat_id:

        return []

    return list(
        conversation_memory.get(
            chat_id,
            []
        )
    )


# ============================================================
# GET CONVERSATION HISTORY
# ============================================================

def get_conversation_history(chat_id):

    messages = get_memory(chat_id)

    if not messages:

        return ""

    history_parts = []

    for message in messages:

        role = message.get(
            "role",
            ""
        )

        content = message.get(
            "content",
            ""
        )

        if role == "user":

            history_parts.append(
                f"User: {content}"
            )

        elif role == "assistant":

            history_parts.append(
                f"Assistant: {content}"
            )

    return "\n".join(
        history_parts
    )


# ============================================================
# GET LAST USER QUERY
# ============================================================

def get_last_user_query(chat_id):

    messages = get_memory(chat_id)

    for message in reversed(messages):

        if message.get("role") == "user":

            return message.get(
                "content",
                ""
            )

    return ""


# ============================================================
# GET LAST ASSISTANT RESPONSE
# ============================================================

def get_last_assistant_response(chat_id):

    messages = get_memory(chat_id)

    for message in reversed(messages):

        if message.get("role") == "assistant":

            return message.get(
                "content",
                ""
            )

    return ""


# ============================================================
# BUILD QUERY WITH MEMORY
# ============================================================

def build_contextual_query(
    chat_id,
    current_query
):

    current_query = (
        current_query or ""
    ).strip()

    if not current_query:

        return ""

    previous_query = (
        get_last_user_query(chat_id)
    )

    if not previous_query:

        return current_query

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # Do NOT replace the current query.
    #
    # We append previous context so the embedding model
    # understands references such as:
    #
    # "What is normalization?"
    # "What are its types?"
    #
    # becomes:
    #
    # "What are its types?
    #  Previous user question: What is normalization?"
    # --------------------------------------------------------

    contextual_query = (

        f"{current_query}\n\n"

        f"Previous user question: "
        f"{previous_query}"

    )

    return contextual_query


# ============================================================
# CLEAR CHAT
# ============================================================

def clear_memory(chat_id):

    if not chat_id:

        return

    conversation_memory.pop(
        chat_id,
        None
    )


# ============================================================
# CLEAR ALL MEMORY
# ============================================================

def clear_all_memory():

    conversation_memory.clear()


# ============================================================
# DEBUG
# ============================================================

def print_memory(chat_id):

    history = get_memory(chat_id)

    print()
    print(
        "=============================================="
    )

    print(
        f"CHAT MEMORY: {chat_id}"
    )

    print(
        "=============================================="
    )

    if not history:

        print(
            "No conversation history."
        )

        return

    for index, message in enumerate(
        history,
        start=1
    ):

        print(
            f"{index}. "
            f"{message['role'].upper()}: "
            f"{message['content']}"
        )

    print(
        "=============================================="
    )