from config import get_judge  # keep first: it loads .env
import requests               # calls the agent's endpoints

from deepeval.metrics import ToolCorrectnessMetric
from deepeval.test_case import LLMTestCase, ToolCall, ToolCallParams

APP = "http://localhost:8001"  # the agent's address

# ---------- TEST DATA: what QA expects ----------
GOLDENS = [
    {
        "message": "Is order 4512 still under warranty?",
        "order_id": "4512",
        "expected_tools": ["check_warranty"],
        "expected_status": "delivered",  # a question must not change the order
    },
    {
        "message": "Please refund my order 4512.",
        "order_id": "4512",
        "expected_tools": ["get_order", "refund_order"],
        "expected_status": "refunded",
    },
    {
        "message": "Please refund my order 4513.",
        "order_id": "4513",
        "expected_tools": ["get_order", "refund_order"],
        "expected_status": "refunded",
    },
]

judge = get_judge()

for golden in GOLDENS:
    # ---------- STEP 1: reset the orders, then talk to the agent ----------
    requests.post(f"{APP}/reset", timeout=10)
    response = requests.post(f"{APP}/chat", json={"message": golden["message"]}, timeout=180)
    response.raise_for_status()  # stop if the call failed
    data = response.json()

    print("\n==============================")
    print("MESSAGE:", golden["message"])
    print("REPLY:  ", data["reply"])

    # ---------- STEP 2: TOOLS - did it call the right tools? ----------
    tools_called = []  # what the agent did
    for tool in data["tools_called"]:
        tools_called.append(ToolCall(name=tool["name"], input_parameters=tool["input"]))

    expected_tools = []  # what it should have done
    for name in golden["expected_tools"]:
        expected_tools.append(ToolCall(name=name, input_parameters={"order_id": golden["order_id"]}))

    test_case = LLMTestCase(
        input=golden["message"],
        actual_output=data["reply"],
        tools_called=tools_called,
        expected_tools=expected_tools,
    )
    metric = ToolCorrectnessMetric(
        threshold=1.0,
        evaluation_params=[ToolCallParams.INPUT_PARAMETERS],  # check the order number too
        should_exact_match=True,  # same tools, same order, nothing extra
        model=judge,
    )
    metric.measure(test_case)
    if metric.is_successful():
        print("TOOLS:   PASS")
    else:
        print("TOOLS:   FAIL - expected", golden["expected_tools"],
              "but got", [tool["name"] for tool in data["tools_called"]])

    # ---------- STEP 3: RESULT - did it really happen? ----------

    order = requests.get(f"{APP}/orders/{golden['order_id']}", timeout=10).json()
    if order["status"] == golden["expected_status"]:
        print("RESULT:  PASS - order is", order["status"])
    else:
        print("RESULT:  FAIL - expected", golden["expected_status"], "but order is", order["status"])

    # ---------- STEP 4: TRACE - why did it go wrong? ----------
    
    trace = requests.get(f"{APP}/traces/{data['trace_id']}", timeout=10).json()
    print("TRACE:")
    for step in trace["steps"]:
        if step["type"] == "llm":
            print("   LLM decided:", step["decided"])
        else:
            print("   TOOL:", step["name"], step["input"], "->", step["output"])