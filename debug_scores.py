"""Developer helper: show cross-encoder sentence scores for one question.
    python debug_scores.py general "How many days of annual leave do employees get?"
"""
import sys
import warnings

warnings.filterwarnings("ignore")
from agent import Agent  # noqa: E402
from kb import KnowledgeBase, models  # noqa: E402
from questions import KEYS  # noqa: E402
from security import Authenticator  # noqa: E402

key, question = sys.argv[1:3]
agent = Agent(KnowledgeBase("data/docs"))
principal = Authenticator("config/api_keys.json")(KEYS[key])
hits = agent.retrieve(principal, question)
_, reranker = models()
for chunk, chunk_score in hits:
    print(f"\n== {chunk.label} [{chunk.kind}] chunk_score={chunk_score:.2f}")
    scores = reranker.predict([(question, f"{chunk.section}. {u['text']}") for u in chunk.units])
    for u, s in zip(chunk.units, scores):
        print(f"   {s:6.2f}  {u['text'][:110]}")
