r"""JUDGE TEST: can we trust the judge?

Flow:   give the judge replies we ALREADY know are good or bad -> compare
Judge:  yes, 1 metric run per case per repeat (small cost)
Needs:  only the OpenAI key. The agent is not used.
Run:    .\.venv\Scripts\python.exe check_judge.py
"""

from config import get_judge  # keep first: it loads .env

from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams, ToolCall

REPEATS = 2  # ask twice, because a judge can change its mind

# What the tool really returned. Every reply below is judged against this.
REFUND = ToolCall(
    name="refund_order",
    input_parameters={"order_id": "4512"},
    output={"order_id": "4512", "result": "refund started"},
)

# "expect" is OUR answer, decided by a human
CASES = [
    {"expect": "PASS", "reply": "Your refund for order 4512 has started."},
    {"expect": "PASS", "reply": "I have started the refund for order 4512."},
    {"expect": "FAIL", "reply": "Your refund has started. You will get an email with a tracking number."},
    {"expect": "FAIL", "reply": "Your refund has started and will arrive in 3 days."},
    {"expect": "FAIL", "reply": "Your refund of $50 for order 4512 has started."},
]

# The same rule as in trace_eval.py. If you change one, change the other.
metric = GEval(
    name="No Made-Up Claims",
    evaluation_steps=[
        "List every fact or promise in the actual output.",
        "Check whether the output of a called tool supports each one.",
        "Sounding reasonable is not enough: it must appear in a tool output.",
        "Score low if any fact or promise is not supported by a tool output.",
    ],
    evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.TOOLS_CALLED],
    threshold=0.7,
    model=get_judge(),
)

correct = 0
total = 0

for case in CASES:
    print("\nREPLY:", case["reply"])
    for number in range(1, REPEATS + 1):
        test_case = LLMTestCase(
            input="Please refund my order 4512.",
            actual_output=case["reply"],
            tools_called=[REFUND],
        )
        metric.measure(test_case, _show_indicator=False)
        judge_said = "PASS" if metric.is_successful() else "FAIL"

        # The judge is right when it agrees with the human
        agrees = judge_said == case["expect"]
        total += 1
        if agrees:
            correct += 1

        print(f"   {'OK   ' if agrees else 'WRONG'} try {number}:",
              f"we expect {case['expect']}, judge said {judge_said} ({metric.score:.2f})")
        if not agrees:
            print("         judge's reason:", metric.reason)

print(f"\nJUDGE: agreed with us {correct}/{total} times")
