import os                       # reads environment variables
from dotenv import load_dotenv  # copies .env values into the environment

# Must run BEFORE importing deepeval, which reads its settings on import
load_dotenv()

from deepeval.models import OpenAIModel

def get_judge():
    # An empty key counts as False, so we stop with a clear message
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Add your OPENAI_API_KEY to .env first")
    return OpenAIModel(model=os.getenv("JUDGE_MODEL", "gpt-4.1-mini"))

if __name__ == "__main__":
    judge = get_judge()
    # generate() returns two things: the reply and what it cost in dollars
    reply, cost = judge.generate("Reply with only the word: ready")
    print("JUDGE:", reply)
    print("COST: $", cost)