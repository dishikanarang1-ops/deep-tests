from config import get_judge  # keep first: it loads .env
import requests

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCase

URL = "http://localhost:8000/ask"  # for Azure: change this and add sign-in

# QA writes these from the policy document, not from the bot's answers
GOLDENS = [
    {
        "question": "How many days does an approved refund take?",
        "expected": "Approved refunds are paid in 5 working days.",
    },
    {
        "question": "I dropped my headphones in water. Can I get them repaired for free?",
        "expected": "No. The 12 month warranty does not cover water damage.",
    },

    {
        "question": "How long does standard shipping take?",
        "expected": "Standard shipping takes 3 to 5 working days.",
    },

    {
        "question": "When will I get my money back?",
        "expected": "Approved refunds are paid in 5 working days.",
    },
]

judge = get_judge()

for golden in GOLDENS:
    # 1. Call the app, like a real user would
    response = requests.post(URL, json={"question": golden["question"]}, timeout=180)
    response.raise_for_status()
    data = response.json()
    print(data)

    # 2. Put everything the judge needs into one test case
    test_case = LLMTestCase(
        input=golden["question"],
        actual_output=data["answer"],
        expected_output=golden["expected"],
        retrieval_context=data["retrieved_context"],
    )

    print("\n==============================")
    print("QUESTION:", golden["question"])
    print("ANSWER:  ", data["answer"])
    print("FOUND:   ", data["retrieved_context"])

    # 3. Score the retriever first, then the LLM
    metrics = [
        ContextualRecallMetric(threshold=0.7, model=judge),
        ContextualRelevancyMetric(threshold=0.3, model=judge),
        FaithfulnessMetric(threshold=0.7, model=judge),
        AnswerRelevancyMetric(threshold=0.7, model=judge),
    ]
    for metric in metrics:
        metric.measure(test_case)
        result = "PASS" if metric.is_successful() else "FAIL"
        print(f"{result} | {metric.__name__} | {metric.score:.2f} | {metric.reason}")