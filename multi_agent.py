"""
DEV SIDE: three agents working together, with DeepEval tracing.

                    +--> refund agent (traced_agent.py): takes actions
  message -> manager
                    +--> policy agent (this file): only answers questions
"""

import re

import requests
from deepeval.tracing import observe

from traced_agent import MODEL, URL, shop_agent  # shop_agent = our refund agent

POLICIES = [
    "Refunds: Approved refunds are paid to the original payment method in 5 working days.",
    "Shipping: Standard shipping takes 3 to 5 working days and costs 99 rupees.",
    "Warranty: Headphones have a 12 month warranty. It does not cover water damage.",
]


@observe(type="llm")
def ask_llm(instructions, message):
    """One plain question to the LLM, without tools."""
    response = requests.post(URL, timeout=180, json={
        "model": MODEL, "temperature": 0,
        "messages": [{"role": "system", "content": instructions},
                     {"role": "user", "content": message}]})
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


# ---------- AGENT 2: answers policy questions ----------
@observe(type="tool")
def search_policy(question):
    """Return the policy that shares the most words with the question."""
    def words(text):
        return set(re.findall(r"[a-z0-9]+", text.lower()))
    return max(POLICIES, key=lambda policy: len(words(question) & words(policy)))


@observe(type="agent")
def policy_agent(message):
    policy = search_policy(message)
    return ask_llm(f"Answer in one sentence, using only this policy: {policy}", message)


# ---------- AGENT 3: the manager, who only decides who should help ----------
@observe(type="agent")
def manager_agent(message):
    choice = ask_llm(
        "Choose who should handle the customer's message. Reply with one word only.\n"
        "REFUND = the customer wants you to refund a specific order now.\n"
        "POLICY = the customer is asking a question about rules, times or costs.",
        message,
    )
    if "REFUND" in choice.upper():
        return shop_agent(message)
    return policy_agent(message)
