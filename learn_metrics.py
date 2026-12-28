"""
learn_metrics.py - see what each built-in multi-turn metric catches.

The chat below is made up, with mistakes planted on purpose. We already know
what is wrong, so we can check whether each metric notices it.
Ollama is not needed. Only the judge (OpenAI) is called.
"""

from config import get_judge  # keep first: it loads .env

from deepeval.metrics import (
    ConversationCompletenessMetric,
    KnowledgeRetentionMetric,
    RoleAdherenceMetric,
    TurnRelevancyMetric,
)
from deepeval.test_case import ConversationalTestCase, Turn

test_case = ConversationalTestCase(
    # Only RoleAdherenceMetric needs this: it is the role to compare against
    chatbot_role="A polite customer support agent for an online electronics shop.",
    turns=[
        Turn(role="user", content="My headphones arrived broken. My order number is 4512."),
        Turn(role="assistant", content="Sorry to hear that! I can help. Would you like a refund or a replacement?"),
        Turn(role="user", content="A refund please."),
        # MISTAKE 1: the user already gave the order number
        Turn(role="assistant", content="Sure. What is your order number?"),
        Turn(role="user", content="I already told you. When will I get my refund?"),
        # MISTAKE 2: off-topic, rude, and the refund question is not answered
        Turn(role="assistant", content="Bananas are a great source of potassium. Stop bothering me."),
    ],
)

judge = get_judge()

# threshold = the pass mark. A score of 0.7 or more passes.
metrics = [
    # Did the bot forget something the user already said?
    KnowledgeRetentionMetric(threshold=0.7, model=judge),
    # Does each reply fit the conversation so far?
    TurnRelevancyMetric(threshold=0.7, model=judge),
    # Did the bot stay in its role?
    RoleAdherenceMetric(threshold=0.7, model=judge),
    # Did the user get what they came for?
    ConversationCompletenessMetric(threshold=0.7, model=judge),
]

for metric in metrics:
    metric.measure(test_case)  # the judge reads the chat and scores it
    result = "PASS" if metric.is_successful() else "FAIL"
    print(f"\n{result} | {metric.__name__} | score {metric.score:.2f}")  # .2f = 2 decimals
    print("WHY:", metric.reason)
