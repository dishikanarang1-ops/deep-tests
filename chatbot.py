"""The chatbot we are testing: a Copilot Studio bot.

Needs in .env:  RAIMA_URL and RAIMA_TOKEN
Quick check:    python chatbot.py
"""

import json
import os
from urllib.parse import urlsplit, urlunsplit

import requests
from dotenv import load_dotenv

load_dotenv()  # reads .env

# Remembers which conversation we are in, so the bot keeps the context
conversation_id = None


def send(url, body):
    """Send one request. Return the bot's text and the conversation id."""
    headers = {
        "Authorization": f"Bearer {os.getenv('RAIMA_TOKEN')}",  # proves who you are
        "Accept": "text/event-stream",  # the reply comes in small pieces
    }
    response = requests.post(url, json=body, headers=headers, stream=True, timeout=120)
    if response.status_code != 200:
        # 401 = token wrong or expired, 403 = no access, 404 = wrong URL
        raise RuntimeError(f"Chatbot call failed: {response.status_code} {response.text[:300]}")

    chat_id = response.headers.get("x-ms-conversationid")
    texts = []
    event = None
    for raw_line in response.iter_lines():
        line = raw_line.decode("utf-8")
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:") and event == "activity":
            activity = json.loads(line[5:])
            if activity.get("type") == "message":  # skip "typing" and other events
                texts.append(activity.get("text") or "")
                chat_id = activity.get("conversation", {}).get("id") or chat_id
    return "\n".join(texts), chat_id


def new_chat():
    """Start a fresh conversation. Call this before EACH golden."""
    global conversation_id
    if not os.getenv("RAIMA_URL") or not os.getenv("RAIMA_TOKEN"):
        raise SystemExit("Add RAIMA_URL and RAIMA_TOKEN to .env first")
    greeting, conversation_id = send(os.environ["RAIMA_URL"], {"emitStartConversationEvent": True})
    return greeting


def ask(question):
    """Send one message in the current conversation and return the reply."""
    if conversation_id is None:  # first message: open a conversation
        new_chat()
    # Example: .../conversations?api-version=1 -> .../conversations/<id>?api-version=1
    parts = urlsplit(os.environ["RAIMA_URL"])
    url = urlunsplit(parts._replace(path=f"{parts.path.rstrip('/')}/{conversation_id}"))
    activity = {"type": "message", "text": question, "conversation": {"id": conversation_id}}
    reply, _ = send(url, {"activity": activity})
    return reply


# Runs only when you start this file directly, not when another file imports it
if __name__ == "__main__":
    print("GREETING:", new_chat())
    print("BOT:", ask("Hello, what can you help me with?"))
