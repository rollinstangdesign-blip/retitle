# Official Hook Integration Status

Checked against the official Codex and Claude Code hook documentation on 2026-07-26.

## Codex

Codex exposes `Stop` and `SessionEnd` lifecycle events. A `Stop` command hook receives the current `session_id`, `turn_id`, `cwd`, and an optional transcript path.

Do not attach this skill directly to the Codex `Stop` event yet:

- Current Codex hooks execute only `command` handlers. Parsed `prompt` and `agent` handlers are skipped.
- The title decision requires semantic judgment from the active agent, while a command hook cannot invoke the active Skill or its native `set_thread_title` tool.
- The transcript path is explicitly not a stable interface. Do not build title generation around parsing it.
- Starting a second `codex exec` run from the hook would add another model call and would not be the same active turn.

The safe Codex path remains implicit or explicit Skill activation inside the active turn, followed by the official native title tool.

Official source: <https://learn.chatgpt.com/docs/hooks>

## Claude Code

Claude Code exposes `Stop`, `TaskCompleted`, and `SessionEnd` events. Its `Stop` event supports `command`, `prompt`, `agent`, HTTP, and MCP-tool handlers, and provides the active `session_id`.

A Claude `Stop` bridge is technically possible, but should remain opt-in until it has a bounded trigger policy:

- `Stop` fires after every response, including trivial conversation.
- A prompt hook adds a model evaluation on every matching stop.
- A command hook can ask the main agent to continue and invoke this Skill, but needs an official recursion guard and still adds an extra agent step.
- `TaskCompleted` is narrower but only covers work represented through Claude's task lifecycle, so it cannot cover every substantial conversational task.
- `SessionEnd` is too late for the active agent to generate a contextual title and cannot block termination.

The safe Claude path for this version is automatic Skill discovery plus explicit or model-selected invocation. Prototype the `Stop` bridge separately and measure false triggers, extra turns, and UI synchronization before enabling it globally.

Official sources:

- <https://code.claude.com/docs/en/hooks>
- <https://code.claude.com/docs/en/hooks-guide>

## Promotion gate for an automatic hook

Enable a global hook only after a prototype proves all of these:

1. It runs at most once for a completed substantial turn.
2. It skips trivial, partial, blocked, and user-named-title turns.
3. It targets the exact calling session ID.
4. It uses only the native title interface or official Agent SDK.
5. It verifies the updated title without reading or writing private session storage.
6. It cannot loop or add an unbounded number of model calls.
