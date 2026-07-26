# Official platform adapters

## Scope

Use this reference only after the completion gate in `SKILL.md` passes. The shared policy chooses the title; the adapter only writes and verifies it.

## Codex

Preferred runtime tool:

```text
codex_app.set_thread_title({ title })
```

Omit `threadId` to target the calling thread. A successful host receipt contains the bound thread ID and title. When `list_threads` is available, verify by returned thread ID rather than by title, working directory, or update time.

The public Codex App Server method is `thread/name/set`, which accepts an explicit `threadId` and `name`, updates loaded or persisted threads, and emits `thread/name/updated`.

Official reference: <https://learn.chatgpt.com/docs/app-server#api-overview>

The runtime title tool is host-dependent. Do not attempt to connect to an unknown App Server or derive a thread ID when the host does not expose the tool.

## Claude Code CLI

Use the official Claude Agent SDK mutation:

```python
from claude_agent_sdk import rename_session

rename_session(session_id, title, directory=project_directory)
```

The skill obtains the calling ID from the official `${CLAUDE_SESSION_ID}` substitution and the project directory from `${CLAUDE_PROJECT_DIR}`. The bundled helper validates the session inputs and the shared dated-title policy, invokes `rename_session`, and reads the custom title back through the SDK.

Official references:

- Skills substitutions: <https://code.claude.com/docs/en/skills#available-string-substitutions>
- Agent SDK `rename_session`: <https://code.claude.com/docs/en/agent-sdk/python#rename_session>
- Hook title fields: <https://code.claude.com/docs/en/hooks>

The v1 skill does not rely on lifecycle hooks. A future plugin may use official `UserPromptSubmit.sessionTitle` or `SessionStart.sessionTitle` for lifecycle assistance, but `Stop` does not provide a direct title output field.

## Unsupported surfaces

- A Codex host without a current-thread title tool.
- Claude Desktop, which does not expose a non-interactive native session-title interface usable by this skill.
- Other consumer Claude chat surfaces without Claude Code CLI skill and SDK access.
- Any environment where the platform cannot provide the calling session or thread ID.

On unsupported surfaces, output the proposed title and the unsupported reason. Do not mutate platform-owned storage.
