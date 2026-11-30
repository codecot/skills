# Skills — prompts & agents from a working software factory

A small, curated library of prompts, skills, and agent setups I actually use —
extracted from a self-referential spec-to-code engine (Factory) and daily
applied-AI work. Built in the open.

**This is not a mega-collection.** The excellent broad libraries already exist.
This one is narrow and opinionated, with one theme: **verification over vibes.**
Skills here are built around evidence, honest uncertainty, and keeping human
judgement in the loop:

- reviews that must point to files, not impressions
- recon that says `UNKNOWN` instead of guessing
- audits that separate what a system ENFORCES from what it merely STATES
- RAG that abstains instead of inventing
- critics that argue with reasons, and never hold veto

## Install in Claude Code

```
/plugin install codecot --marketplace codecot/skills
```

Or in two steps: `/plugin marketplace add codecot/skills`, then
`/plugin install codecot@codecot`. Skills then show up as `codecot:<name>`
(for example `codecot:grill-my-spec`), agents as subagents. In any other agent
or chat, open a card and paste it: every `skills/<name>/SKILL.md` is still a
plain card.

## Structure

- `skills/` — single-purpose prompts, one folder per skill (`skills/<name>/SKILL.md`),
  usable as Claude Code skills or pasted into any capable agent
  (Claude Code, Codex, Cursor, a chat). Each is a versioned card with
  provenance: where it came from, what it's for, its known limits.
- `tools/` — small executable tools that carry the same theme into code.
  Currently: `runbook` — a markdown setup document whose steps verify themselves
  (checks, critical gates, human steps, undo, `node` and `python` blocks, and a
  `render` command that shows the document with its step states as one HTML page),
  `chat-usage` — counts your own local VS Code Copilot Chat history (span,
  months, models, longest sessions, retry loops) for the `ai-usage-audit` skill,
  and `compaction-audit` — reads your local Claude Code transcripts and shows when
  each session was compacted, what triggered it, the context before and after,
  and how long the session had been idle.
- `examples/` — small runnable examples that put one idea of the library into code.
  Currently: `langgraph-delivery-loop` — a spec-to-merge loop (dispatch, review, fix
  rounds, a person at the merge) written as a LangGraph graph, with a table of what
  the framework covers and what stays your own work. Needs `pip install langgraph`.
- `agents/` — fuller agent/subagent definitions (roles with contracts).
  Currently: `spec-writer`, `snapshot-reviewer`, `cycle-closer` — ported from Factory's contours (sanitized) —
  and `spec-drafter`, `memory-snapshot-reviewer`, `cycle-close-verifier` — ported from the operator-side subagents used alongside Factory (sanitized).

## Why versioned cards

Every skill carries its lineage — which real work produced it and what changed
between versions. A prompt you can't trace is a prompt you can't trust or fix.
(The same rule my factory applies to its own generated code.)

## Status

Early. Skills are added as they graduate from daily use — not scraped, not
generated in bulk. If something here is wrong or has a sharper form, open an
issue: adversarial review is the point.

— Volodymyr Pasichnyk · [codecot.com](https://codecot.com)

## Added 2026-11

- Claude Code plugin: the repo is now its own marketplace (`.claude-plugin/`); cards moved to `skills/<name>/SKILL.md` with front matter, agents got front matter, card text unchanged. Card template: `docs/card-template.md`.
- `prose-check` — three passes before a text goes public: meaning (is there a claim, does each sentence earn its place), LLM stamps (a scanner in `scripts/` that exits 1 on any hit), facts (a source for every number). Hands back the text, its claim, what was cut and what is unverified.

## Added 2026-10

- `runbook-author` — turn a step-by-step instruction into a runbook: outcomes as headings, honest checks or an explicit human step, idempotent `do`, `undo` for everything that must be cleaned up, secrets never in the file. Pairs with `tools/runbook` v2 (`node` blocks, `render`).

- `handover-brief` — a spoken-English brief of a system you work on (screens, measures, data flow, failure path, ownership), identifiers replaced by bracketed categories, UNKNOWN where the code is silent; read it on the machine the repo lives on before it travels.
- `contribution-report` — a factual "my contribution" report from your own git history, one quarter at a time, then one merge pass; UNCLEAR over guessing; nothing leaves the machine the repositories live on.

## Added 2026-09

- `recon-principle-audit` — audit a codebase against a principle list: ENFORCED / STATED / ABSENT / CONTRADICTED, with paths. Prose is not mechanism. Pairs with `recon-system-map`.
- `spec-canon-compaction` — turn a pile of specs into one living canon per subsystem, every sentence sourced, contradictions listed for a human; specs stay as the ledger.
