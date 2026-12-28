"""QA SIDE: did the manager choose the right agent, and was the job done?"""

import json

from config import get_judge  # keep first: it loads .env

from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import TaskCompletionMetric

from multi_agent import manager_agent
from traced_agent import orders, reset_orders

# expected_agent  = who should handle the message
# expected_status = what order 4512 should be afterwards
GOLDENS = [
    {"message": "Please refund my order 4512.",
     "expected_agent": "shop_agent", "expected_status": "refunded"},
    {"message": "How long does standard shipping take?",
     "expected_agent": "policy_agent", "expected_status": "delivered"},
    # TRICKY: it mentions a refund and an order, but it's only a question
    {"message": "If I return order 4512, how many days will the refund take?",
     "expected_agent": "policy_agent", "expected_status": "delivered"},
]

dataset = EvaluationDataset(goldens=[Golden(input=g["message"]) for g in GOLDENS])
metric = TaskCompletionMetric(threshold=0.7, model=get_judge())

statuses = []
for golden in dataset.evals_iterator(metrics=[metric]):
    reset_orders()                    # every test starts with clean orders
    manager_agent(golden.input)       # DeepEval records the trace
    statuses.append(orders["4512"])   # remember what really happened


def print_steps(spans, parent, indent):
    """Print the steps started by 'parent', then the steps inside each one."""
    for span in spans:
        if span.get("parentUuid") == parent:
            print("   " * indent + f"{span['type']}: {span['name']} -> {str(span['output'])[:90]}")
            print_steps(spans, span["uuid"], indent + 1)


# ---------- Read the saved run and check it ----------
with open(".deepeval/.latest_run_full.json", encoding="utf-8") as file:
    test_cases = json.load(file)["testCases"]

for golden, status, case in zip(GOLDENS, statuses, test_cases):
    print("\n==============================")
    print("MESSAGE:", golden["message"])
    print("REPLY:  ", case["actualOutput"])

    trace = case["trace"]
    spans = trace["agentSpans"] + trace["llmSpans"] + trace["toolSpans"]
    spans.sort(key=lambda s: s["startTime"])  # oldest first
    print("TRACE:")
    print_steps(spans, parent=None, indent=1)

    # CHECK 1 - ROUTING: which agent did the manager choose?
    chosen = [s["name"] for s in trace["agentSpans"] if s["name"] != "manager_agent"]
    print("ROUTING:", "PASS" if chosen == [golden["expected_agent"]] else "FAIL",
          "- expected", golden["expected_agent"], "got", chosen)

    # CHECK 2 - RESULT: is the order in the right state?
    print("RESULT: ", "PASS" if status == golden["expected_status"] else "FAIL",
          "- expected", golden["expected_status"], "got", status)

    # CHECK 3 - TASK: does the judge think the job was done?
    score = case["metricsData"][0]
    print("TASK:   ", "PASS" if score["success"] else "FAIL", f"{score['score']:.2f} |", score["reason"])
