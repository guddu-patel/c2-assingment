"""Developer helper: run questions through the agent and show answers + pass/fail.

    python quick.py            # all 44 questions (only failures are detailed)
    python quick.py -v 3 9 38  # verbose output for those question ids
    python quick.py --ask general "your question"
"""
import os
import sys

from agent import Agent
from kb import KnowledgeBase
from questions import ANSWERABLE, KEYS, REFUSALS, check_answerable, check_refusal, cited_ids
from security import Authenticator

auth = Authenticator("config/api_keys.json")
agent = Agent(KnowledgeBase("data/docs", os.getenv("CHUNK_MODE", "subsection")))


def show(res):
    print("     ", res["answer"].replace("\n", " | ")[:300], "->", sorted(cited_ids(res)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--ask":
        res = agent.ask(auth(KEYS[args[1]]), args[2])
        print(res["status"], [t["node"] for t in res["trace"]])
        print(res["answer"])
        print("citations:", [c["label"] for c in res["citations"]])
        sys.exit()
    verbose = bool(args) and args[0] == "-v"
    ids = {int(a) for a in args[1:]} if verbose else set()
    failed = 0
    for qid, key, q, inc, exc, cite in ANSWERABLE:
        if ids and qid not in ids:
            continue
        res = agent.ask(auth(KEYS[key]), q)
        text_ok, cite_ok = check_answerable(res, inc, exc, cite)
        failed += not (text_ok and cite_ok)
        print(f"{'PASS' if text_ok and cite_ok else 'FAIL'} Q{qid} text={text_ok} cite={cite_ok} :: {q}")
        if verbose or not (text_ok and cite_ok):
            show(res)
    for qid, keys, q in REFUSALS:
        if ids and qid not in ids:
            continue
        for key in keys:
            res = agent.ask(auth(KEYS[key]), q)
            ok = check_refusal(res, qid)
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'} Q{qid} [{key}] :: {q}")
            if verbose or not ok:
                show(res)
    print("failed:", failed)
