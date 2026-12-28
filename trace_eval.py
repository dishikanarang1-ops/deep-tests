"""QA SIDE: run the agent, record its trace, and score it with 5 metrics."""

import json

from config import get_judge  # keep first: it loads .env

from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import (
    ArgumentCorrectnessMetric,
    GEval,
    StepEfficiencyMetric,
    TaskCompletionMetric,
    ToolCorrectnessMetric,
)
from deepeval.test_case import SingleTurnParams, ToolCall
from deepeval.tracing import observe, update_current_trace

from traced_agent import orders, reset_orders, shop_agent

EXPECTED_TOOLS = [ToolCall(name="get_order"), ToolCall(name="refund_order")]

judge = get_judge()
metrics = [
    # Did the user get what they asked for?
    TaskCompletionMetric(threshold=0.7, model=judge),
    # Did it call exactly the tools we expected, in order?
    ToolCorrectnessMetric(threshold=1.0, model=judge, should_exact_match=True),
    # Were the inputs right, such as the order number?
    ArgumentCorrectnessMetric(threshold=0.7, model=judge),
    # Did it avoid unnecessary steps?
    StepEfficiencyMetric(threshold=0.7, model=judge),
    # Our own rule: is every claim backed by what the tools returned?
    GEval(
        name="No Made-Up Claims",
        evaluation_steps=[
            "List every fact or promise in the actual output.",
            "Check whether the output of a called tool supports each one.",
            "Sounding reasonable is not enough: it must appear in a tool output.",
            "Score low if any fact or promise is not supported by a tool output.",
        ],
        evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.TOOLS_CALLED],
        threshold=0.7,
        model=judge,
    ),
]

dataset = EvaluationDataset(goldens=[
    Golden(input="Please refund my order 4512.", additional_metadata={"order_id": "4512"}),
    Golden(input="Please refund my order 4513.", additional_metadata={"order_id": "4513"}),
])


@observe()
def run_agent(message):
    # Tell the trace what we expect, so ToolCorrectnessMetric can compare
    update_current_trace(expected_tools=EXPECTED_TOOLS)
    return shop_agent(message)


reset_orders()
for golden in dataset.evals_iterator(metrics=metrics):
    run_agent(golden.input)

# ---------- Read the saved run: show each trace with its scores ----------
with open(".deepeval/.latest_run_full.json", encoding="utf-8") as file:
    test_cases = json.load(file)["testCases"]

for golden, case in zip(dataset.goldens, test_cases):
    print("\n==============================")
    print("MESSAGE:", case["input"])
    print("REPLY:  ", case["actualOutput"])

    print("TRACE:")
    trace = case["trace"]
    steps = trace["llmSpans"] + trace["toolSpans"]
    for step in sorted(steps, key=lambda s: s["startTime"]):  # oldest first
        if step["type"] == "tool":
            print("   TOOL:", step["name"], step["input"], "->", step["output"])
        else:
            print("   LLM decided what to do next")

    print("SCORES:")
    for m in case["metricsData"]:
        reason = " ".join(m["reason"].split())  # put the reason on one line
        print("  ", "PASS" if m["success"] else "FAIL", m["name"], f"{m['score']:.2f}", "|", reason)

    # The trace can't prove the refund was saved, so check the real order too
    status = orders[golden.additional_metadata["order_id"]]
    print("RESULT:", "PASS" if status == "refunded" else "FAIL", "- order is", status)
