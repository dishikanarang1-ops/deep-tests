import requests  # sends HTTP calls to an API

# The chatbot we are testing (Ollama, on your computer)
URL = "http://localhost:11434/v1/chat/completions"
MODEL = "llama3.2:1b"

# The API has no memory, so we keep the conversation in this list
history = []

def ask(question):
    # 1. Add our question to the conversation
    history.append({"role": "user", "content": question})

    # 2. Send the WHOLE conversation, not just the new question
    response = requests.post(URL, json={"model": MODEL, "messages": history}, timeout=180)
    response.raise_for_status()  # stop here if the call failed

    # 3. Pull the reply text out of the JSON
    answer = response.json()["choices"][0]["message"]["content"]

    # 4. Save the reply, so the next turn can see it
    history.append({"role": "assistant", "content": answer})
    return answer

# Runs only when you start this file directly, not when another file imports it
if __name__ == "__main__":
    print("BOT:", ask("Hi, I'm Disha. I want to visit Japan and I am vegetarian."))
    print("BOT:", ask("What is my name, and what food do I need?"))