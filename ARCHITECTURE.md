# DeepEval framework architecture

## 1. The big picture

```text
 +----------------+      +--------------------+      +-----------------+
 | 1. GOLDENS     | ---> | 2. APP UNDER TEST  | ---> | 3. TEST CASE    |
 | question +     |      | chatbot, RAG or    |      | question +      |
 | expected result|      | agent              |      | real answer     |
 +----------------+      +--------------------+      +--------+--------+
                                                              |
                                                              v
 +----------------+      +--------------------+      +-----------------+
 | 6. REPORT      | <--- | 5. SCORE + REASON  | <--- | 4. METRICS      |
 | pass or fail   |      | compared with the  |      | most of them ask|
 | per test       |      | threshold          |      | the JUDGE model |
 +----------------+      +--------------------+      +-----------------+

 For agents, add one check outside DeepEval:
 RESULT CHECK = look at the real order. Did it really happen?
```

## 2. What each part does

| Part | Job | In this project | Who owns it |
|---|---|---|---|
| Golden | The question and the expected result, written **before** the run | `GOLDENS` lists, `data/goldens.json` | QA |
| App under test | Gives the real answer | `chatbot.py`, `rag-app-dev`, `agent-app-dev`, `traced_agent.py`, `multi_agent.py` | Dev |
| Test case | The golden **plus** what the app really did | `LLMTestCase`, `ConversationalTestCase` | QA |
| Metric | Checks **one** thing | `FaithfulnessMetric`, `GEval`, ... | QA |
| Judge model | Reads the test case and decides the score | `get_judge()` in `config.py` | QA |
| Threshold | The pass mark | `threshold=0.7` | QA with the product owner |
| Trace | A record of every step inside the app | `@observe` | Dev adds it, QA reads it |

There are two models. **Don't mix them up:**

- **App model** (`llama3.2:1b` on Ollama): the student being tested
- **Judge model** (`gpt-4.1-mini` on OpenAI): the teacher who marks the work

## 3. Three ways to run the metrics

| Way | Use it when | Example |
|---|---|---|
| `metric.measure(test_case)` | You want to learn or control each score | `rag_eval.py`, `agent_eval.py` |
| `evaluate(test_cases, metrics)` | You have finished test cases to score together | `multi_turn_eval.py` |
| `dataset.evals_iterator(metrics)` | The metrics need the trace | `trace_eval.py`, `multi_agent_eval.py` |

## 4. Which test case and metrics?

| Testing | Test case | Metrics |
|---|---|---|
| Multi-turn chat | `ConversationalTestCase` + `Turn` | Knowledge Retention, Turn Relevancy, Role Adherence, Conversation Completeness |
| RAG: search | `LLMTestCase` + `retrieval_context` | Contextual Recall, Contextual Relevancy |
| RAG: answer | the same test case | Faithfulness, Answer Relevancy |
| Agent: tools | `LLMTestCase` + `tools_called` | Tool Correctness, Argument Correctness |
| Agent: whole run | the trace | Task Completion, Step Efficiency |
| Your own rule | either one | `GEval`, `ConversationalGEval` |

## 5. Two ways to test an app

```text
 A. THROUGH THE URL (black box): the app is deployed, for example on Azure
    agent_eval.py --HTTP--> agent-app-dev      QA sees only what the API returns

 B. THROUGH THE CODE (white box): QA can run the app's code
    trace_eval.py --import--> traced_agent.py  QA sees every step (@observe)
```

## 6. Multi-agent flow

```text
                           +--> shop_agent   --> get_order, refund_order
 message --> manager_agent |
                           +--> policy_agent --> search_policy

 Check: ROUTING (right agent?)  RESULT (order correct?)  TASK (job done?)
```

## 7. Files

| File | Tests | Needs |
|---|---|---|
| `config.py` | Creates the judge | OpenAI key in `.env` |
| `multi_turn_eval.py` | A whole conversation | Ollama |
| `learn_metrics.py` | A made-up chat | Nothing else |
| `rag_eval.py` | RAG app through its URL | Ollama, `rag-app-dev` running (port 8000) |
| `agent_eval.py` | Agent through its URL | Ollama, `agent-app-dev` running (port 8001) |
| `trace_eval.py` | One agent with tracing | Ollama |
| `multi_agent_eval.py` | Three agents with tracing | Ollama |

## 8. Finding the cause of a failure

| What you see | Likely cause |
|---|---|
| `ConnectionError`, `404`, `401` | Test setup, not the bot |
| Contextual Recall is low | The search didn't find the right text |
| Recall is high, Faithfulness is low | The LLM ignored or changed the text |
| Tool Correctness is low | The LLM chose the wrong tools |
| Tools are right, RESULT fails | The tool itself is broken |
| ROUTING fails | The manager chose the wrong agent |
| The score changes on every run | The judge is unsure: read the answer yourself |

## 9. Rules we follow

1. Write expected results from the requirements, never from the bot's answer.
2. Reset the data before every agent test.
3. Read the reason, not only the score. The judge can be wrong.
4. For actions such as refunds, always check the real result.
5. Keep keys in `.env` and never share that file.
