---
name: retitle
description: Refresh the active Codex or Claude Code CLI session title after a substantial task has been completed and verified, or manage Retitle's opt-in global Codex policy. Use when the conversation's original title is stale, the goal changed materially, the delivered result is more specific than the opening request, the user explicitly asks to rename the current session, or the user asks to enable, inspect, or disable automatic Retitle evaluation across Codex tasks. Do not use on Claude Desktop or for partial, blocked, trivial, or ordinary conversational turns.
---

# Retitle

Update only the calling session's native title. Derive the title from the conversation context currently available to the agent and write it through an official platform interface.

## Safety contract

- Use only an official Codex thread-title tool or the official Claude Agent SDK.
- Never edit SQLite, JSONL, rollout files, session indexes, caches, or “most recent session” records directly.
- Never guess a target session from timestamps, working directories, or file modification order.
- Never create a second model call merely to generate the title; use the current agent's understanding.
- Never claim success without an interface receipt and read-back verification when the platform supports it.
- Preserve a title that the user explicitly named or asked to keep.

## Choose the operating mode

- **Explicit:** If the user asks to rename or refresh the current title, apply one verified update.
- **Auto opted-in:** If the user enabled automatic title refreshes in this conversation, apply an update after each substantial verified completion.
- **Unconfirmed implicit:** If neither condition holds, propose the title without writing it. Ask once whether automatic refreshes should be enabled for this conversation.

Treat a previous verified update by this skill in the same conversation as evidence that automatic refreshes remain enabled, unless the user disables them.

## Manage global Codex opt-in

When the user asks to enable, inspect, or disable automatic Retitle evaluation across Codex tasks, use the bundled `scripts/manage_global_agents.py` manager.

- `status` is read-only and may run without confirmation.
- Before `enable` or `disable`, obtain explicit user approval because the command changes the active global Codex instructions file.
- The manager selects a nonempty `~/.codex/AGENTS.override.md` when present; otherwise it selects `~/.codex/AGENTS.md`.
- It owns only the marked `retitle:global-policy` block, preserves all other content, backs up an existing target before a change, writes atomically, and fails closed on malformed markers.
- After a change, tell the user to start a new Codex task or restart Codex because global instructions are loaded at session startup.

Run from this Skill directory:

```bash
python3 scripts/manage_global_agents.py enable
python3 scripts/manage_global_agents.py status
python3 scripts/manage_global_agents.py disable
```

Global opt-in means the agent evaluates Retitle once before the final response of each substantial completed and verified task. It does not rename ordinary conversation, incomplete work, or every response.

## Workflow

### 1. Pass the completion gate

Rename only when all are true:

1. The substantial requested outcome is delivered, not merely planned or diagnosed.
2. Proportionate verification has completed, or the task is a non-implementation result that needs no test.
3. No required work remains except an optional next step or a separate future phase.
4. The final title can describe a durable topic or outcome without exposing secrets or personal data.

Stop without renaming when the task is partial, blocked, interrupted, awaiting required user input, or only a small conversational turn.

### 2. Decide whether the title is stale

Compare the opening request, the evolved goal, the delivered result, and the current title when it is available. Update only when the new title would materially improve identification of the session. Do not churn titles for wording, punctuation, progress percentages, or minor implementation details.

### 3. Generate one durable title

- Use `MMDD anchor｜outcome` by default. If the anchor is too broad or conflicts with a recent title, use `MMDD object·focus｜outcome`.
- Derive `MMDD` from the local calendar date explicitly supplied by the session environment. It represents the substantial completion captured by this title, not session creation time.
- Update the date only when the semantic title also merits an update. Never rename solely because the calendar date changed.
- Put the term the user would search for in `anchor`; put the durable delivery, fix, verification, or decision in `outcome`.
- Keep at most one `·` and exactly one `｜`. Keep the whole title within 32 half-width display cells, approximately 16 Chinese characters.
- Validate the candidate with the bundled `scripts/title_policy.py --expected-mmdd <MMDD> --title <title>` before writing when shell execution is available.
- Avoid generic titles such as “任务完成”, “处理问题”, “继续优化”, “Work done”, or “Update”.
- Avoid extra dates, percentages, emoji, ticket IDs, and status labels unless the user or project convention requires them.
- Remove credentials, customer data, local usernames, and other sensitive identifiers.

Examples: `0726 登录流程｜鉴权边界修复`; `0726 发布脚本·回滚｜演练验证`.

If the user explicitly supplies an exact title, preserve it even when it does not follow this format. For Claude Code, pass `--allow-freeform-title` only in that explicit case.

### 4. Select the official adapter

#### Codex

1. Discover `codex_app.set_thread_title` or `codex_app__set_thread_title` in the current tool set.
2. Call it with only `title`; omit `threadId` so the host binds the calling thread.
3. Require a response containing the same title and a thread ID.
4. If `list_threads` is available, list a small recent page without a search query and confirm that returned thread ID has the new title.

If the tool is unavailable, report the Codex surface as unsupported. You may show `/rename <title>` as a manual fallback, but do not report an automatic update.

#### Claude Code CLI

Read [references/platform-adapters.md](references/platform-adapters.md), then run:

```bash
sh "${CLAUDE_SKILL_DIR}/scripts/run_claude_rename.sh" rename \
  --session-id "${CLAUDE_SESSION_ID}" \
  --title "<title>" \
  --expected-mmdd "<MMDD>" \
  --directory "${CLAUDE_PROJECT_DIR}"
```

Require JSON output with `status: "renamed"` and `verified: true`. If the helper reports a missing SDK, provide the prerequisite from `scripts/requirements-claude.txt`; do not install it automatically.

This adapter supports Claude Code CLI sessions only. Claude Desktop does not expose a non-interactive native session-title interface usable by this skill. On Claude Desktop, propose the title without claiming or attempting an update.

### 5. Report the result

State the new title and whether native read-back verification succeeded. If the official interface is missing or verification fails, state that the title was not verified and leave the existing title alone when possible.

## Failure rules

- Treat a missing official tool, missing session ID, invalid SDK receipt, permission denial, or mismatched read-back as a failed update.
- If a write may have succeeded but read-back fails, report `write_unverified`; do not retry against a guessed session.
- Do not fall back to terminal-tab titles because they do not update native session history.
- Do not broaden support claims from one host or version to all Codex or Claude surfaces.

## Hook boundary

Read [references/hook-integration.md](references/hook-integration.md) before attaching this skill to a lifecycle hook. Do not enable a global hook merely because a `Stop` event exists: the hook must preserve the completion gate, avoid recursion, and avoid adding a model call to every ordinary turn.
