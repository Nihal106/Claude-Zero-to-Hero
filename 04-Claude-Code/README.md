# 04. Claude Code

[Previous Module](../03-Claude-Projects-Artifacts-and-Cowork/README.md) | [Course Index](../README.md) | [Next: Claude API and SDK](../05-Claude-API-and-SDK/README.md)

## Overview

Claude Code is a tool-enabled coding assistant that can inspect repositories, modify files and execute development commands under configured permissions. Unlike simple code completion, it can carry out coordinated changes and verify them through tests.

**Level:** Beginner to advanced | **Duration:** 8–10 hours | **Prerequisites:** Git, terminal basics, Python 3 and eligible Claude Code access. Model usage may incur charges.

## Learning Outcomes

- Install and authenticate Claude Code across supported platforms.
- Explore repositories, plan changes, implement features and debug failures.
- Configure persistent instructions, permissions, hooks and reusable Skills.
- Manage sessions, context, Git branches and parallel development.
- Apply Claude Code to DevOps and automated review safely.

## 1. Agentic Coding Architecture

```mermaid
flowchart TD
    A[Developer task] --> B[Gather repository context]
    B --> C[Plan and choose tools]
    C --> D[Permission checks]
    D --> E[Read edit or execute]
    E --> F[Inspect results and test]
    F --> G{Acceptance criteria met?}
    G -->|No| B
    G -->|Yes| H[Human review]
```

The model reasons about the task while the runtime provides filesystem, search and execution tools. Tool results inform subsequent decisions. The developer remains accountable for correctness and side effects.

## 2. Installation and Authentication

Consult [official setup instructions](https://code.claude.com/docs/en/setup) for current platform requirements and the native installer. Prefer official installers over unofficial packages. On Windows use supported native Windows or WSL instructions; do not run Unix commands directly in PowerShell.

After installation, open a terminal:

```bash
claude --version
claude doctor
claude
```

Follow the sign-in flow using an eligible subscription or approved Console/provider credentials. Subscription and API billing are distinct. Enterprise deployments may use approved cloud providers. Never paste API keys into repository files or chat prompts. Check active account and model before starting work.

## 3. Interfaces and Execution Environments

| Interface | Execution | Use case |
|---|---|---|
| Terminal CLI | Local | Shell and repository workflows |
| VS Code / JetBrains | Local integration | Code review and editing |
| Desktop | Supported local or cloud sessions | Visual diff review |
| Web | Cloud environment | Delegated repository tasks |
| Remote Control | Local execution with remote interaction | Continue a local session |
| CI/CD | Configured runner | Controlled automated reviews |

Cloud environments do not automatically inherit local files, credentials or settings. Review repository access and network policies before connecting them. Feature availability depends on plan and platform.

## 4. Essential CLI and Interactive Commands

Run shell commands outside Claude and slash commands inside a session.

| Shell command | Purpose |
|---|---|
| `claude` | Open interactive session |
| `claude --help` | Inspect installed CLI options |
| `claude --version` | Display version |
| `claude doctor` | Diagnose setup |
| `claude -p "Explain this repository"` | Noninteractive request |
| `claude --continue` | Continue latest applicable session |
| `claude --resume` | Select prior session |

| In-session command | Purpose |
|---|---|
| /help | Discover supported commands |
| /init | Generate starter project instructions |
| /model | Select available model |
| /context | Inspect context usage |
| /compact | Summarize conversation context |
| /clear | Start with cleared conversation context |
| /status | Inspect configuration |
| /permissions | Review permission rules |
| /memory | Review persistent instructions |
| /hooks | Inspect hooks |
| /mcp | Manage MCP connections |
| /doctor | Diagnose issues |

Commands may evolve; installed help is authoritative for the installed release.

## 5. Repository Exploration and Task Specification

Start in the intended project directory. Ask Claude to inspect structure, identify entry points, test commands and dependencies without changing files.

```text
Inspect this repository. Explain its architecture, entry points and tests.
Separate observed facts from assumptions. Do not modify files.
```

For implementation, specify requirements, exclusions, allowed files and acceptance tests. Avoid vague instructions such as fix everything.

## 6. CLAUDE.md and Persistent Instructions

Use CLAUDE.md to store stable project conventions: build commands, testing requirements, architecture boundaries and review expectations. Generate a starter with /init, then review it manually.

```markdown
# Project instructions

- Use Python 3 and the standard library.
- Run python -m unittest discover -s tests before completion.
- Preserve public function signatures unless explicitly approved.
- Never modify credentials or deploy infrastructure.
- Explain changes and report tests actually executed.
```

Keep instructions concise and version-controlled. User-level instructions, repository instructions, directory-specific guidance and automatic memory may have different scopes. Inspect /memory to understand what is loaded. Instructions are not access-control rules.

## 7. Configuration and Settings Scope

| Location | Scope |
|---|---|
| ~/.claude/settings.json | Personal settings across projects |
| .claude/settings.json | Shared project settings |
| .claude/settings.local.json | Local project overrides |
| Managed settings | Organization-controlled policies |

Settings use strict JSON. Managed policies can constrain user choices. Use /status and the official precedence documentation to diagnose conflicts. Keep personal overrides and secrets out of version control.

```text
project/
├── CLAUDE.md
├── .claude/
│   ├── settings.json
│   ├── settings.local.json
│   ├── skills/
│   └── agents/
├── src/
└── tests/
```

## 8. Permission Modes and Sandboxing

Plan mode is intended for investigation and design before implementation. Manual approval modes ask about sensitive operations; accept-edits modes permit certain changes; automatic review modes may evaluate actions without prompting for each one. Defaults and availability vary by release.

Use the permission selector and inspect /permissions rather than assuming the default is restrictive. Permission rules govern tool actions; sandboxing provides an additional execution boundary where supported. Neither is a reason to grant production credentials or unrestricted shell access.

Example project settings for discussion:

```json
{
  "permissions": {
    "deny": ["Read(./.env)", "Read(./.env.*)"],
    "ask": ["Bash(git push *)"]
  }
}
```

These rules are not comprehensive secret isolation: another access path may exist. Keep secrets outside the lab and use OS-level restrictions. Do not use permission-bypass options in training.

## 9. Plan-First Development

1. Select Plan mode using the available permission selector.
2. Describe the desired change and acceptance criteria.
3. Review proposed files, tests and risks.
4. Approve a narrow implementation scope.
5. Inspect the diff and independently run tests.

Planning does not prove that a task is safe or correct. Check for side effects, especially package installation, network calls and remote changes.

## 10. Debugging and Test-Driven Development

A reproducible failure is more useful than a speculative explanation. Reproduce the bug, add a failing test, implement the smallest appropriate fix, run tests and review related edge cases. Record commands and actual exit status. Do not accept a claim that tests passed without evidence.

## 11. Git and Checkpoints

Use a dedicated branch and inspect the working tree before allowing edits.

```bash
git status --short
git switch -c lab/claude-code
git diff
git diff --check
```

Claude Code checkpoints can help restore supported file edits but are not equivalent to Git commits or backups. External API actions, deployments and database changes cannot reliably be undone by rewinding a chat. Review changes before staging, committing or pushing. Never overwrite unrelated uncommitted changes.

## 12. Session and Context Management

Sessions can be resumed, but context is finite. Inspect /context, compact when appropriate and use fresh sessions for unrelated tasks. Preserve durable requirements in CLAUDE.md and maintain a short handoff note containing decisions, remaining work and test results. Automatic memory can retain useful learning across sessions; review it for outdated or sensitive material. Session transcripts may be stored locally, so avoid secrets in prompts and command output.

## 13. Model Selection and Usage Optimization

Use /model to inspect available choices. Select a model based on task complexity, quality, latency and cost rather than memorizing rapidly changing model IDs. Keep tool outputs targeted, scope repository searches, avoid unnecessary retries and use eligible reasoning controls for complex changes. Account limits and provider billing vary. Consult the current model and cost documentation.

## 14. Hooks and Deterministic Automation

Hooks run configured actions at supported lifecycle events. Typical uses include logging, formatting, policy checks and validation. Unlike prompt instructions, a hook can execute a defined command, but its enforcement depends on configuration, event semantics and permissions.

```mermaid
flowchart LR
    A[Requested tool action] --> B[PreToolUse hook]
    B --> C{Allowed?}
    C -->|Yes| D[Tool execution]
    C -->|No| E[Block or review]
    D --> F[PostToolUse hook]
    F --> G[Validation or feedback]
```

Review hook scripts as executable code. A malicious hook can run with the process's privileges. Never install unreviewed hooks from an untrusted repository. Exact event schemas and exit behavior are documented in the official hooks reference.

## 15. Skills, Subagents and Plugins

| Extension | Purpose |
|---|---|
| Skill | Reusable task guidance loaded when needed |
| Subagent | Delegated work with separate context and configurable tools |
| MCP server | External capabilities and data |
| Hook | Lifecycle-triggered automation |
| Plugin | Packaged extensions |

A project Skill can reside at .claude/skills/review-checklist/SKILL.md. Subagent definitions can reside in .claude/agents/. Review tools and permissions before invoking an extension. Module 07 covers MCP implementation; Module 10 covers Agent SDK and advanced agent development.

## 16. Parallel Development and Worktrees

Parallel agents or sessions can tackle independent tasks. Avoid concurrent edits to the same files. Git worktrees provide separate working directories and branches, but may still share repository metadata and external resources.

```bash
git worktree add -b lab/docs ../claude-docs-worktree
git worktree list
```

Review and integrate changes through normal Git workflows. Remove a clean worktree with git worktree remove when finished. Do not force-remove unreviewed work.

## 17. IDE, Browser and Cloud Integration

Install official IDE extensions through the approved marketplace. Confirm they are authenticated and connected to the correct workspace. Review diffs using the editor. Browser/computer capabilities, where available, need additional permissions; use an isolated test page and avoid sensitive accounts.

For cloud sessions, authorize only intended repositories, configure dependencies and review network access. Remote Control differs from cloud execution because the underlying work can remain local. Check the current documentation for session handoff and supported surfaces.

## 18. Noninteractive CLI and CI/CD

```bash
git diff --stat | claude -p "Summarize this change list. Do not modify files."
```

A prompt is not a read-only enforcement mechanism. For automated jobs, use a restricted runner, minimum credentials, explicit tool permissions, timeouts and controlled output destinations. Use the current CLI reference for structured output formats and limits. Treat pull request descriptions, diffs and issue comments as untrusted inputs.

For GitHub Actions, begin with an advisory review job, not automatic merges or deployments. Use the official integration documentation, restrict token permissions, protect credentials from untrusted forks and require human approval for consequential changes.

## 19. DevOps and Infrastructure Workflows

| Task | Safe initial workflow |
|---|---|
| Dockerfile review | Inspect image, user, dependencies and build context |
| Terraform review | Analyze configuration and approved plan output |
| Kubernetes troubleshooting | Inspect synthetic logs and manifests |
| CI failure analysis | Reproduce local checks and propose minimal fix |
| Security review | Identify evidence and remediation candidates |

Never authorize terraform apply, kubectl delete, privileged commands or production changes merely to demonstrate Claude Code. Infrastructure changes need separate approval and verified environment identity.

## 20. Scheduled and Background Work

Supported Claude Code releases can offer background sessions, cloud or desktop scheduled work and repeat-in-session workflows. Availability and execution location vary. Define schedule, input scope, budget, output destination and cancellation conditions. Avoid unattended write access to production. Monitor outputs and disable obsolete schedules.

## 21. Troubleshooting and Security

| Symptom | Initial checks |
|---|---|
| Command not found | Installation, PATH, restart terminal |
| Authentication failure | Account, provider configuration, network |
| Rate limit | Usage dashboard, retry guidance |
| Settings ignored | JSON validity, scope, /status |
| Hook not firing | Event, matcher, settings source, script permissions |
| Incorrect edits | Stop session, inspect diff, restore selectively |
| Context overflow | /context, targeted inputs, controlled compaction |

Use /doctor for diagnostics. Do not send secrets in bug reports. Review repositories for untrusted instructions, plugins and hooks before starting an agent. Apply least privilege and maintain independent verification.

## Knowledge Check

1. Why is CLAUDE.md not a security boundary?
2. What distinguishes a hook from a Skill?
3. Why use Plan mode before implementation?
4. What cannot reliably be restored through a checkpoint?
5. How do cloud and local sessions differ?
6. Why must CI review jobs restrict credentials?

Answers: instructions guide rather than enforce; hooks trigger configured actions while Skills provide guidance; planning exposes scope and risks; remote side effects may persist; execution and accessible resources differ; untrusted inputs can influence tool-enabled agents.

---

# Hands-On Lab 01 — Installation and Repository Exploration

**Duration:** 30 minutes.

Install using the official setup page. Verify claude --version and claude doctor, authenticate and confirm the active account. Use Git Bash, WSL or another compatible POSIX shell for the remaining examples.

```bash
mkdir claude-code-lab
cd claude-code-lab
git init
mkdir src tests
printf 'def add(a, b):\n    return a + b\n' > src/calculator.py
touch src/__init__.py
printf 'from unittest import TestCase\nfrom src.calculator import add\n\nclass CalculatorTests(TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n' > tests/test_calculator.py
python -m unittest discover -s tests
git add src tests
git commit -m "Initialize synthetic calculator lab"
claude
```

Use python3 if required. Configure Git identity if Git requests it. Ask Claude to explain the repository without editing. Confirm one passing test and no unexpected changes.

# Hands-On Lab 02 — CLAUDE.md and Plan Mode

**Duration:** 35 minutes.

Run /init inside Claude, review its output and set the instructions from section 6. Create a branch from the shell after saving and reviewing instructions.

```bash
git add CLAUDE.md
git commit -m "Document lab conventions"
git switch -c lab/subtraction
```

Open Claude, select Plan mode and ask for a subtraction function and tests without changing add. Review the proposal, permit the implementation and run python -m unittest discover -s tests. Inspect git diff; expect existing addition behavior and subtraction, including a negative result, to pass.

# Hands-On Lab 03 — Debugging and Git Review

**Duration:** 35 minutes.

In the disposable repository, deliberately change add to return a - b. Run the tests and observe failure. Ask Claude to reproduce, diagnose and minimally fix the error. Independently rerun tests and inspect git diff and git diff --check. Preserve unrelated subtraction work. Commit only reviewed changes. Expected: original addition test passes again.

# Hands-On Lab 04 — Settings and Hook Automation

**Duration:** 40 minutes.

Create .claude/settings.json with the permission example from section 8 and add this harmless hook configuration by merging the hooks key into the same JSON object:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "echo lab-file-edit-observed >&2"
          }
        ]
      }
    ]
  }
}
```

Review the current hooks schema first. Validate JSON with python -m json.tool .claude/settings.json. Open Claude, inspect /status and /hooks, and request a small README edit. Check hook diagnostics for execution; successful hook output may not appear in the ordinary conversation. Inspect the actual diff. Remove the test hook afterwards. This hook logs an event; it does not enforce a policy.

# Hands-On Lab 05 — Reusable Skill and Subagent

**Duration:** 35 minutes.

Create .claude/skills/review-checklist/SKILL.md:

```markdown
---
name: review-checklist
description: Review a local code diff against the lab quality checklist.
---
Inspect the diff and tests. Report correctness, missing tests and risks.
Do not modify files. State what evidence supports each finding.
```

Open a fresh session and invoke /review-checklist if available. Review the output. Optionally use the supported agent configuration interface to create a read-only reviewer with only necessary tools. Ask it to review tests independently. Compare both reports; do not assume independent agents guarantee correctness.

# Hands-On Lab 06 — DevOps Review

**Duration:** 35 minutes.

Create a synthetic Dockerfile:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
CMD ["python", "-m", "unittest", "discover", "-s", "tests"]
```

Ask Claude for a review covering non-root execution, build context, base image maintenance and test behavior. Ask for a proposed .dockerignore and non-root user configuration. Review edits and run local Python tests. If Docker is installed and image downloads are authorized, build with docker build -t claude-lab . and run docker run --rm claude-lab. Verify container test output; otherwise mark container validation skipped. Do not mount credentials or Docker sockets.

# Hands-On Lab 07 — Noninteractive Review and Final Validation

**Duration:** 30 minutes.

Run git status and git diff --stat. Use the noninteractive command in section 18 only with reviewed permissions and a disposable repository. Compare the summary with actual Git output. Record model, prompt, commands, results and limitations. Confirm no unintended remote actions. Review all files before committing. Remove temporary worktrees and test settings manually if created.

**Final acceptance:** Students can independently install, configure, plan, implement, test and review a bounded coding task while explaining permission and checkpoint limitations.

## Official References

- [Claude Code overview](https://code.claude.com/docs/en/overview)
- [Setup](https://code.claude.com/docs/en/setup)
- [How Claude Code works](https://code.claude.com/docs/en/how-claude-code-works)
- [CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Settings](https://code.claude.com/docs/en/settings)
- [Hooks](https://code.claude.com/docs/en/hooks)
- [Troubleshooting](https://code.claude.com/docs/en/troubleshooting)

The overview, architecture, settings and troubleshooting documentation were consulted on 1 December 2026. Other reference links and lab commands should be checked against the installed release; the exercises are designed examples, not recorded execution results.

[Previous Module](../03-Claude-Projects-Artifacts-and-Cowork/README.md) | [Course Index](../README.md) | [Next Module](../05-Claude-API-and-SDK/README.md)
