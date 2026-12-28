"""The AGENT, with DeepEval tracing added. @observe records each function's
input and output, so together they make the trace."""

import json

import requests
from deepeval.test_case import ToolCall
from deepeval.tracing import observe, update_current_trace

URL = "http://localhost:11434/v1/chat/completions"
MODEL = "llama3.2:1b"
SYSTEM_PROMPT = (
    "You are a support agent for an online electronics shop. "
    "Use the tools to look up facts and take actions. Never guess. "
    "To refund an order, first call get_order, then call refund_order. "
    "Keep the final reply to one or two sentences."
)

orders = {}


def reset_orders():
    orders.update({"4512": "delivered", "4513": "delivered"})


# ---------- TOOLS: the actions the agent can take ----------
@observe(type="tool")
def get_order(order_id):
    return {"order_id": order_id, "status": orders.get(order_id, "not found")}


@observe(type="tool")
def refund_order(order_id):
    if order_id != "4513":  # PRACTICE BUG: 4513 is never saved
        orders[order_id] = "refunded"
    return {"order_id": order_id, "result": "refund started"}


TOOLS = {"get_order": get_order, "refund_order": refund_order}


def describe(name, text):
    """Tells the LLM that a tool exists and what input it needs."""
    return {"type": "function", "function": {
        "name": name, "description": text,
        "parameters": {"type": "object", "required": ["order_id"],
                       "properties": {"order_id": {"type": "string"}}}}}


TOOL_LIST = [
    describe("get_order", "Look up an order's status."),
    describe("refund_order", "Refund an order."),
]


# ---------- LLM: decides what to do next ----------
@observe(type="llm")
def call_llm(messages):
    response = requests.post(URL, timeout=180, json={
        "model": MODEL, "messages": messages, "tools": TOOL_LIST, "temperature": 0})
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


# ---------- AGENT: LLM -> tool -> LLM -> reply ----------
@observe(type="agent")
def shop_agent(message):
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message}]
    tools_called = []  # the tool metrics need this list
    update_current_trace(tools_called=tools_called)

    for _ in range(5):  # at most 5 rounds, so it can't run forever
        answer = call_llm(messages)
        if not answer.get("tool_calls"):
            return answer["content"]  # no more tools: this is the final reply

        messages.append(answer)
        for call in answer["tool_calls"]:
            name = call["function"]["name"]
            arguments = json.loads(call["function"]["arguments"])
            try:
                result = TOOLS[name](**arguments)
            except Exception as error:  # e.g. the LLM forgot the order number
                result = {"error": str(error)}
            tools_called.append(ToolCall(name=name, input_parameters=arguments, output=result))
            update_current_trace(tools_called=tools_called)
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result)})
    return "Sorry, I could not finish this request."
