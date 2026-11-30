"""A spec-to-merge delivery loop written as a LangGraph graph.

No model calls and no API key: every node is a stub you replace. The file shows
which parts of such a loop the framework covers (shared state, routing, stopping
for a person, saving after every step) and which it leaves to you (long rounds,
artifacts, convergence).

    dispatch -> await_round -> review -> route
       ^                                   |-- blocking findings, rounds left ----> dispatch
       |___________________________________|
                                           |-- blocking findings, no rounds left -> human_gate
                                           '-- clean review ----------------------> human_gate
"""
from __future__ import annotations

import operator
from typing import Annotated, Callable, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

MAX_ROUNDS = 3


class State(TypedDict, total=False):
    spec: str                                  # id of the written spec
    round: int
    branch: str                                # pointers to the work: the work itself lives in git
    commit: str
    findings: list[str]                        # blocking findings of the last review
    verdict: str                               # "merged" or "rejected"
    log: Annotated[list[str], operator.add]    # reducer: every write is appended


def dispatch(state: State) -> dict:
    """Hand the round to a runner and return at once."""
    n = state.get("round", 0) + 1
    branch = f"spec/{state['spec']}-r{n}"
    return {"round": n, "branch": branch, "log": [f"round {n}: dispatched on {branch}"]}


def await_round(state: State) -> dict:
    """Park until the runner reports. Nothing runs while the graph waits."""
    event = interrupt({"waiting_for": "runner", "branch": state["branch"]})
    return {"commit": event["commit"], "log": [f"round {state['round']}: runner pushed {event['commit']}"]}


def make_review(reviewer: Callable[[State], list[str]]) -> Callable[[State], dict]:
    """Wrap a reviewer (in real use: a model from another vendor) as a node."""
    def review(state: State) -> dict:
        findings = reviewer(state)
        return {"findings": findings, "log": [f"round {state['round']}: review, {len(findings)} blocking"]}
    return review


def route(state: State) -> str:
    """Another round while there are blocking findings and rounds left; otherwise a person."""
    if state["findings"] and state["round"] < MAX_ROUNDS:
        return "dispatch"
    return "human_gate"


def human_gate(state: State) -> dict:
    """A person decides, after a clean review or when the loop did not converge."""
    reason = "clean review" if not state["findings"] else f"not converged after {state['round']} rounds"
    answer = interrupt({"waiting_for": "person", "reason": reason,
                        "commit": state["commit"], "findings": state["findings"]})
    verdict = "merged" if answer == "merge" else "rejected"
    return {"verdict": verdict, "log": [f"person: {answer} ({reason})"]}


def build(reviewer: Callable[[State], list[str]], checkpointer=None):
    g = StateGraph(State)
    g.add_node("dispatch", dispatch)
    g.add_node("await_round", await_round)
    g.add_node("review", make_review(reviewer))
    g.add_node("human_gate", human_gate)
    g.add_edge(START, "dispatch")
    g.add_edge("dispatch", "await_round")
    g.add_edge("await_round", "review")
    g.add_conditional_edges("review", route, ["dispatch", "human_gate"])
    g.add_edge("human_gate", END)
    return g.compile(checkpointer=checkpointer or MemorySaver())


def waiting_for(app, cfg: dict):
    """What the parked graph is waiting for, or None when the run has finished."""
    snap = app.get_state(cfg)
    return snap.tasks[0].interrupts[0].value if snap.next else None


def demo() -> None:
    # round 1 comes back with one blocking finding, round 2 is clean
    app = build(lambda s: ["no test for empty input"] if s["round"] == 1 else [])
    cfg = {"configurable": {"thread_id": "spec-17"}}
    runner_events = iter([{"commit": "a1b2c3d"}, {"commit": "e4f5a6b"}])

    app.invoke({"spec": "17"}, cfg)
    while (wait := waiting_for(app, cfg)) is not None:
        print("parked:", wait)
        answer = next(runner_events) if wait["waiting_for"] == "runner" else "merge"
        app.invoke(Command(resume=answer), cfg)   # an event or a person resumes the same thread

    final = app.get_state(cfg).values
    print("verdict:", final["verdict"], "| rounds:", final["round"], "| commit:", final["commit"])
    for line in final["log"]:
        print("  ", line)


if __name__ == "__main__":
    demo()
