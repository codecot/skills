# langgraph-delivery-loop — a spec-to-merge loop as a LangGraph graph

**Runs with:** Python 3.8+ and `pip install langgraph` (tested on 1.0.10 and 1.2.24). No model calls, no API key.

A written spec, an implementing agent, an independent review, fix rounds and a person who merges:
this is a common shape for agentic delivery. The example writes that shape as a LangGraph graph in
about a hundred lines. Every node is a stub, so what you read is the mechanics: which parts of the
loop the framework gives you, and which parts stay your own work.

```mermaid
flowchart LR
    S([START]) --> D[dispatch<br/>hand the round to a runner]
    D --> A{{await_round<br/>interrupt: runner event}}
    A --> R[review<br/>independent reviewer]
    R -- "blocking findings, rounds left" --> D
    R -- "clean, or no rounds left" --> H{{human_gate<br/>interrupt: a person decides}}
    H --> E([END])
```

## Run

```bash
pip install langgraph
python3 delivery_loop.py          # one fix round, then a person merges
python3 test_delivery_loop.py     # 5 tests; skipped when langgraph is not installed
```

## What it prints

```
parked: {'waiting_for': 'runner', 'branch': 'spec/17-r1'}
parked: {'waiting_for': 'runner', 'branch': 'spec/17-r2'}
parked: {'waiting_for': 'person', 'reason': 'clean review', 'commit': 'e4f5a6b', 'findings': []}
verdict: merged | rounds: 2 | commit: e4f5a6b
   round 1: dispatched on spec/17-r1
   round 1: runner pushed a1b2c3d
   round 1: review, 1 blocking
   round 2: dispatched on spec/17-r2
   round 2: runner pushed e4f5a6b
   round 2: review, 0 blocking
   person: merge (clean review)
```

The graph stops three times. Twice it waits for a runner to finish a round, once for a person.
Between those stops no process has to stay alive: the state is saved after every node, and the
same thread is resumed with `Command(resume=...)`.

## What the framework covers, and what stays yours

| The loop needs | LangGraph gives | Still your work |
|---|---|---|
| One record every step reads and updates | `State`, with a reducer on `log` so writes append | Deciding what belongs in it. Here it holds pointers (`branch`, `commit`); the code lives in git |
| "Another round, or a person?" | A conditional edge: `route` reads the state and names the next node | The rule itself. The cap of `MAX_ROUNDS` and the hand-over to a person are three lines you write |
| A person approves the merge | `interrupt()` in `human_gate`, resumed with the person's answer | Who is allowed to answer, and where the question is shown |
| A round that takes half an hour | Nothing by itself: a node that runs the round is executed again from its start after a crash | Dispatch the round and wait for an event, as `dispatch` and `await_round` do |
| Surviving a restart | A checkpointer that saves the state after every node | Choosing a durable one. `MemorySaver` lives in the process; use a database-backed saver in production |
| An independent review | Nothing: a reviewer is one more node | Making it independent in fact: another vendor's model, no access to the author's reasoning |

## Notes & known limits

- The reviewer and the runner are stubs. `build(reviewer)` takes any function from state to a list
  of blocking findings; the demo scripts one. A real runner is whatever resumes the thread when
  the round is done: a webhook, a queue consumer, a CI job.
- Code that stands before `interrupt()` in a node runs again when the node is resumed. Both
  waiting nodes here do nothing before the call, on purpose.
- The example is not a framework recommendation. A loop that already has stored rounds, routing
  and a human merge gains little from being rewritten; the point is to see the mapping.
- Not covered: streaming, time travel to an earlier checkpoint, subgraphs, parallel branches.

## Lineage

Written while describing an existing delivery pipeline in LangGraph terms. The pipeline had state,
routing, a human merge and stored rounds built by hand, and the mapping to the framework's four
primitives turned out to be one to one, with the long round as the exception.

## Changelog

- v1 (2026-11) — initial form: dispatch, await, review, route, human gate; 5 tests.
