from config import get_judge  # keep this first: it loads .env
from chatbot import ask
from deepeval import evaluate
from deepeval.metrics import (
    ConversationalGEval,
    ConversationCompletenessMetric,
    KnowledgeRetentionMetric,TopicAdherenceMetric)
from deepeval.test_case import ConversationalTestCase, MultiTurnParams, Turn

QUESTIONS = [
    "Hi, I'm Disha. I want to visit Japan for 5 days in April.",
    "I am vegetarian and my total budget is 1500 dollars.",
    "Suggest one dish I should try there.",
    "Remind me: what are my name, trip length, diet and budget?",
]

turns = []

for question in QUESTIONS:
    answer = ask(question)
    print("USER:", question)
    print("BOT:", answer, "\n")
    turns.append(Turn(role = "user",content= question))
    turns.append(Turn(role = "assistant", content = answer))

test_case = ConversationalTestCase(turns = turns)

judge = get_judge()
retention = KnowledgeRetentionMetric(threshold=0.7, model=judge)
conv = ConversationCompletenessMetric(threshold=0.7, model=judge)

topic = TopicAdherenceMetric(relevant_topics=["travel", "food", "trip budget"],threshold=0.7,model=judge)

recall = ConversationalGEval(name = "recall",  evaluation_steps=[
        "List the facts the user shared about themselves and their trip.",
        "Check that the final assistant reply states the name, trip length, diet and budget correctly.",
        "Give a low score if any fact is missing or wrong, or if the suggested dish is not vegetarian.",], 
        evaluation_params=[MultiTurnParams.ROLE, MultiTurnParams.CONTENT],threshold=0.7,model=judge,)

evaluate(test_cases= [test_case],metrics = [retention,recall,conv,topic])