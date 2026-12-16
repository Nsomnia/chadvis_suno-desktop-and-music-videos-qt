---
name: token-efficiency
description: Use when a session is long, context is filling up, or a harness offers RTK, RTK-style proxies or output-condensing plugins — targeted reads, batched tool calls, concise output, and never a capability that is not installed.
---

# Token efficiency, portable

Every harness in this repository reads the same `SKILL.md`; what differs is what is
*installed*. This skill names only what any agent can do, and treats a proxy or a
plugin as an option, never as a given.

## Reads

- **Search before read.** `rg` / the search tool first, then read the matching
  region with an offset and limit. A 700-line file read whole for one function is
  the most expensive habit there is.
- **Read the owner, not the copy.** `TECH_DEBT`-style facts live in their owning
  document (`AGENTS.md` names them); a second copy is both stale and paid for twice.
- **Never dump a backlog or a log whole.** `TODO.md` is read with
  `./scripts/task.sh next` or a targeted search; `STATUS/<id>.log` for the task at
  hand.

## Calls

- **Batch independent calls in one round** — reads, searches and edits that do not
  depend on each other. Serialise only when a later call needs an earlier result.
- **One round per step of a chain** that genuinely needs the previous answer.
  Rounds are the cost; retries of a failed call are worse than one careful one.

## Output

- **Say what changed, what works, what was verified, what is blocked.** Do not
  narrate commands, do not restate the request, do not repeat a file's contents
  back in the answer.
- **Caveman style is optional, and only for summaries.** Never in code, docs,
  commit messages, `CHANGELOG.md`, `TODO.md` or anything a reader keeps. A terse
  summary is cheaper; an unclear file is a bug.

## Tools that may or may not exist

- **RTK is Kilo-only guidance** (`.kilo/rules/rtk-rules.md`). Prefer `rtk <cmd>`
  there and only there. OpenCode has no active plugin; do not prefix commands with
  `rtk` in a harness where the binary is absent — a command that fails on a missing
  prefix costs more than the tokens it saves.
- **Check before enabling a plugin or skill from elsewhere.** Its source and its
  compatibility, in the harness that would load it. A claim that a tool is active
  is not evidence that it is.
- **No build or runtime dependency on any of this.** The work still stands with
  no shell, no proxy and no plugin.

## What is never a token saving

- Skipping a read of the owner document before changing behaviour.
- Skipping the gate (`./build.sh --tests --test`, `ctest --test-dir build/tests`,
  `./scripts/lint-qml.sh`) because it is expensive. A false green costs more than
  the run.
- Claiming a build, a lint or a test ran when the device has no compiler. Say
  "not verified" — `docs/dev/TESTING.md` owns what counts as evidence.
