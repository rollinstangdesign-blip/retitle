# Retitle

> 让会话标题跟上真正完成的工作。

[![Tests](https://github.com/rollinstangdesign-blip/retitle/actions/workflows/tests.yml/badge.svg)](https://github.com/rollinstangdesign-blip/retitle/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-111827.svg)](LICENSE)
[![Codex](https://img.shields.io/badge/Codex-Skill-111827.svg)](skills/retitle/SKILL.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code_CLI-Skill-D97757.svg)](skills/retitle/SKILL.md)

![会话标题在长任务完成前后的变化](docs/assets/title-before-after.svg)

Codex 和 Claude Code CLI 的原生会话标题，通常锚定在对话开场。

但一场长对话不会停留在开场：需求被澄清、方向被调整、方案被实现、结果被验证。等任务真正完成时，历史列表里的标题可能还停留在第一句话——它告诉你对话从哪里开始，却没有告诉你最后做成了什么。

**Retitle** 会在重大任务完成并验证后，利用当前 Agent 在这轮会话中已经掌握的上下文，为当前会话生成一个紧凑、可检索的新标题，并通过官方接口写回。

**从按开场归档，变成按成果归档。**

让历史列表不只是聊天记录，而是一份随手可查的工作索引。

## 开始时的标题，不该成为永久标题

**原生标题**

`帮我看看登录流程的问题`

↓ 经过定位、讨论、修复与验证

**任务完成后的标题**

`0726 登录流程｜鉴权边界修复`

现在无需重新打开对话，就能看见完成日期、核心对象和最终成果。

## 它如何工作

当一次重大任务真正完成后，Skill 会：

1. 判断任务是否已经交付并完成必要验证；
2. 比较开场目标、演进后的目标与最终成果；
3. 从当前 Agent 已掌握的上下文中提炼可检索的主题与结果；
4. 生成 `MMDD 锚点｜成果` 格式的紧凑标题；
5. 通过 Codex 或 Claude Code CLI 的官方接口更新当前会话；
6. 在平台支持时回读标题，确认更新成功。

普通闲聊、未完成任务、阻塞状态和微小修改会被跳过，避免标题频繁变化。生成标题复用当前 Agent 的理解，不会仅为命名再启动一次模型调用。

## 标题格式

默认格式：

```text
MMDD 锚点｜成果
MMDD 对象·焦点｜成果
```

- `MMDD`：这项重要成果的完成日期；
- `锚点`：未来最可能用于搜索的项目、对象或问题；
- `成果`：最终交付、修复、验证或决策；
- `·焦点`：对象过于宽泛或容易重名时使用；
- 总宽度不超过 32 个半角显示单元，约等于 16 个中文字符。

示例：

- `0726 登录流程｜鉴权边界修复`
- `0726 发布脚本·回滚｜演练验证`
- `0726 动态标题Skill｜双端验证`

## 支持范围

| 平台 | 原生更新方式 | 当前行为 |
| --- | --- | --- |
| Codex Desktop | 官方当前任务标题工具 | 写入并按任务 ID 回读验证 |
| 其他 Codex 宿主 | 取决于宿主是否暴露当前任务标题工具 | 工具缺失时只建议标题，不声称更新成功 |
| Claude Code CLI | 官方 Claude Agent SDK `rename_session` | 使用明确的会话 ID 写入并回读验证 |
| Claude Desktop | 无可供本 Skill 使用的非交互式原生重命名接口 | 不支持；只建议标题，不声称已更新 |

这个仓库当前只支持 **Codex** 与 **Claude Code CLI**。Claude Desktop 与 Claude Code CLI 是不同的运行表面：前者当前不在支持范围内。Retitle 是一个非官方社区 Skill，只使用平台提供的官方接口；它不会通过修改私有数据库或模拟界面点击来扩大支持范围。

## 安装

要求：

- Python 3.10 或更高版本；
- Codex Desktop，或支持 Skills 的 Claude Code CLI；
- Claude Code CLI 还需要 `claude-agent-sdk>=0.1.49,<0.3`。

先克隆仓库：

```bash
git clone https://github.com/rollinstangdesign-blip/retitle.git
cd retitle
```

### Codex

你可以让 Codex 使用内置的 `$skill-installer` 安装：

```text
Use $skill-installer to install:
https://github.com/rollinstangdesign-blip/retitle/tree/main/skills/retitle
```

也可以手动复制：

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/retitle "${CODEX_HOME:-$HOME/.codex}/skills/"
```

安装后请新开一个 Codex 任务，让 Skill 进入可用列表。

### Claude Code CLI

复制 Skill，并在它自己的虚拟环境中安装官方 Agent SDK：

```bash
mkdir -p "$HOME/.claude/skills"
cp -R skills/retitle "$HOME/.claude/skills/"

python3 -m venv "$HOME/.claude/skills/retitle/.venv"
"$HOME/.claude/skills/retitle/.venv/bin/pip" install \
  -r "$HOME/.claude/skills/retitle/scripts/requirements-claude.txt"
sh "$HOME/.claude/skills/retitle/scripts/run_claude_rename.sh" check
```

安装后请新开一个 Claude Code CLI 会话。Claude Desktop 不适用这套安装与调用方式。

> 如果目标目录中已经存在同名 Skill，请先审阅差异，再有意识地替换；不要把新目录重复复制进旧目录。

### 从旧名称迁移

`retitle` 取代了旧名称 `refresh-session-title`。升级后请确认只保留一个版本，避免 Agent 同时发现两个功能相同的 Skill。旧仓库链接由 GitHub 自动重定向，但新的调用名和安装目录不会自动迁移。

## 使用

### 立即刷新一次

在重大任务已经完成并验证后告诉 Agent：

```text
使用 retitle，按照当前可见的会话上下文刷新当前会话标题。
```

也可以直接调用：Codex 使用 `$retitle`，Claude Code CLI 使用 `/retitle`。

### 在当前长对话中启用自动刷新

在对话开始时说：

```text
在本会话中启用 retitle：每当完成并验证一个重大任务后，
如果原标题已经失真，就自动刷新标题；普通对话不要改名。
```

“自动”仅对当前会话生效。当前版本没有绑定全局 `Stop` Hook，因此不会在每次回复后额外运行一次判断。

### 在所有 Codex 任务中启用

告诉 Codex：

```text
使用 $retitle，为 Codex 启用全局自动标题刷新。
```

Retitle 会先请求你的明确同意，然后在当前生效的全局指令文件中加入一个有边界标记的受管区块：优先使用非空的 `~/.codex/AGENTS.override.md`，否则使用 `~/.codex/AGENTS.md`。已有内容会被保留；发生修改前会创建备份，并以原子方式写入。

启用后，每个新 Codex 任务会在“重大任务已完成并验证”的最终回复前评估一次 Retitle。只有标题已经无法代表最终成果时才会改名；普通闲聊、计划阶段、未完成或受阻任务和微小修改仍会跳过。这不是绑定在每次回复后的全局 Hook，也不会为标题额外发起一次模型调用。

查看状态或关闭：

```text
使用 $retitle，检查 Codex 全局自动标题刷新的状态。
使用 $retitle，关闭 Codex 全局自动标题刷新。
```

启用或关闭后，请新开一个 Codex 任务或重启 Codex，让全局指令重新加载。管理脚本只增删 Retitle 自己的受管区块，不会静默安装，也不会改动其他工作约定。

## 安全边界

- 只更新正在调用 Skill 的当前会话；
- 只使用 Codex 官方标题工具或 Claude 官方 Agent SDK；
- 不编辑 SQLite、JSONL、会话索引、缓存或转录文件；
- 不根据时间、目录或“最近会话”猜测目标；
- 不会在任务未完成、仍被阻塞或只是普通闲聊时改名；
- 写入后尽可能通过官方接口回读；无法验证时明确报告失败；
- 不在标题中放入凭据、客户数据、本机用户名或其他敏感信息。

更多实现边界见 [平台适配说明](skills/retitle/references/platform-adapters.md) 与 [Hook 评估](skills/retitle/references/hook-integration.md)。

## 测试

运行完整测试：

```bash
python3 -m unittest discover -s tests -v
sh -n skills/retitle/scripts/run_claude_rename.sh
```

测试覆盖标题格式、日期校验、显示宽度、会话 ID 绑定、Claude SDK 调用契约、写后回读、全局指令文件选择、备份、幂等、异常闭锁以及私有存储禁用规则。

当前已验证环境快照（2026-07-26）：Codex Desktop 原生标题工具（配套 CLI `0.146.0-alpha.3.1`）、Claude Code CLI `2.1.185`、Claude Agent SDK `0.2.128`、Python `3.13`、macOS。Claude Desktop 的实际测试未发现可供 Skill 使用的非交互式原生重命名能力，因此明确列为不支持。其他版本和操作系统由 CI 的纯逻辑测试覆盖，不据此扩大原生界面支持声明。

## 设计原则

这不是一套晦涩的标题编码，而是一条面向人的检索规则：

> 16 个中文字符左右，不可能复述完整对话；但可以成为一个稳定、唯一、可一眼识别的上下文索引。

标题优先回答两个问题：**这是关于什么？最后做成了什么？**

## License

[MIT](LICENSE)
