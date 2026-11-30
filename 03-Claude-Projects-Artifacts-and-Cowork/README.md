# 03. Claude Projects, Artifacts and Cowork

[Previous Module](../02-Prompt-and-Context-Engineering/README.md) | [Course Index](../README.md) | [Next: Claude Code](../04-Claude-Code/README.md)

## Overview

Claude Projects, Artifacts and Cowork support different ways of collaborating with AI. Projects organize reusable knowledge and instructions; Artifacts provide a dedicated workspace for generated content; Cowork supports delegated multi-step work in eligible environments.

**Level:** Beginner to advanced | **Duration:** 5–6 hours including labs | **Prerequisites:** Modules 01–02, Claude account and authorized sample files.

Feature availability varies by plan, platform, organization settings and release. Check the official documentation before teaching. The labs use synthetic information and do not require paid API access, but some product features may require an eligible subscription.

## Learning Outcomes

- Create and maintain a project knowledge workspace.
- Design reusable project instructions and grounded document workflows.
- Build, revise and validate interactive Artifacts.
- Delegate bounded tasks to Cowork with clear acceptance criteria.
- Understand connectors, file permissions, privacy and human approval.
- Evaluate AI-assisted workflows for quality, cost and productivity.

## 1. Choosing the Right Claude Workspace

| Capability | Best suited for | Example |
|---|---|---|
| Chat | Individual questions and short tasks | Explain an error message |
| Projects | Recurring work with shared reference material | Infrastructure runbook assistant |
| Artifacts | Creating and iterating on standalone content | Interactive incident dashboard |
| Cowork | Delegated multi-step workplace tasks | Organize reports and prepare a summary |
| Claude Code | Repository-oriented software engineering | Implement and test a code change |
| API | Custom application integration | Automated ticket classification |

These capabilities overlap. Choose based on the deliverable, required permissions, repeatability and need for automation.

## 2. Claude Projects

A Project is a workspace that groups conversations and reusable project context. Project knowledge can contain supported reference files, while project instructions define the intended behavior across conversations within the project.

```mermaid
flowchart TD
    P[Project workspace] --> I[Project instructions]
    P --> K[Project knowledge]
    P --> C1[Conversation A]
    P --> C2[Conversation B]
    I --> C1
    I --> C2
    K --> C1
    K --> C2
```

Do not assume every conversation automatically receives the full history of every other conversation. Shared project knowledge, product memory and individual chat history are distinct mechanisms.

### Project instructions vs knowledge

| Component | Purpose |
|---|---|
| Project instructions | Define task rules, style and constraints |
| Knowledge files | Supply reference material and evidence |
| Current conversation | Specify the immediate task |
| Generated outputs | Deliver results for human review |

Example project instructions:

```text
You are a staging infrastructure documentation assistant.
Use the approved project runbooks as evidence.
Distinguish confirmed facts, hypotheses and missing information.
Cite the relevant file and section where possible.
Do not suggest destructive changes.
If documents conflict, identify the conflict instead of guessing.
```

Project instructions guide behavior but do not replace access controls.

## 3. Knowledge Base Design

A useful knowledge base is curated, current and organized around tasks rather than simply containing every available file.

```text
Project knowledge (logical organization)
├── Service inventory
├── Architecture overview
├── Approved runbooks
├── Operational policies
└── Incident examples
```

This is a suggested source organization, not a claim that the project interface supports nested folders.

Include document titles, owners, version numbers and review dates. Remove obsolete copies and identify authoritative sources. Keep sensitive or unrelated data outside the workspace.

When a knowledge collection exceeds available context, retrieval mechanisms may select relevant passages depending on the product and configuration. Retrieval is not guaranteed to find every relevant fact. Ask for source references and verify them manually.

## 4. Document Analysis and Research

Use a repeatable process:

1. Define the question and source scope.
2. Identify relevant documents and their versions.
3. Extract facts and supporting evidence.
4. Compare sources and identify conflicts.
5. Synthesize findings and state uncertainty.
6. Verify citations and obtain review.

```text
Compare the supplied runbooks.
Return a table of shared procedures, conflicting instructions,
missing prerequisites and source references.
Do not resolve conflicting policies without owner confirmation.
```

Research features, when available, can gather external information. Distinguish project documents from external sources, check publication dates and prefer primary documentation. Search results and citations are not automatic proof of correctness.

## 5. Collaboration and Knowledge Governance

Where sharing is available, review project visibility, membership and organizational permissions before adding files. Do not assume a private chat and a shared project have identical access rules.

| Risk | Control |
|---|---|
| Stale procedures | Assign owners and review dates |
| Conflicting policies | Identify authoritative versions |
| Sensitive data exposure | Redact and restrict access |
| Unsupported answers | Require evidence and human review |
| Untrusted document instructions | Treat document text as data |
| Uncontrolled sharing | Verify access before publishing |

For professional use, maintain approved source files outside Claude in a controlled system of record. Projects are not a substitute for enterprise document lifecycle management.

## 6. Claude Artifacts

Artifacts are standalone generated content displayed in a dedicated interface alongside the conversation. Depending on supported capabilities, they can contain documents, code, diagrams, web content and interactive components.

| Artifact type | Example |
|---|---|
| Document | Incident report or training guide |
| Code | Python utility or configuration example |
| Diagram | Mermaid architecture flow |
| Interactive interface | Incident status dashboard |
| Educational content | Quiz or learning simulator |

A generated Artifact is not automatically a production-ready application. Review functionality, accessibility, dependencies and security before deployment.

## 7. Artifact Development Lifecycle

```mermaid
flowchart TD
    A[Define requirements] --> B[Generate artifact]
    B --> C[Inspect preview and source]
    C --> D[Test behavior]
    D --> E{Acceptance criteria met?}
    E -->|No| F[Request targeted revision]
    F --> C
    E -->|Yes| G[Export or share if supported]
```

Example request:

```text
Create an interactive incident dashboard using synthetic data.
Show service name, status and latency.
Include a status filter and summary counts.
Use a responsive layout and accessible labels.
Do not require external APIs, credentials or network requests.
```

When requesting changes, identify what should change and what should remain unchanged. Test earlier functionality after each revision. Preserve an approved copy outside the conversation when needed.

## 8. Interactive Artifacts and Runtime Limitations

Interactive Artifacts may execute supported client-side logic in a controlled environment. Supported libraries, network access, persistence and integrations vary by product and release.

Distinguish the interface from its backend. A dashboard displaying sample data is not a live monitoring system. A simulated login form is not authentication. Do not store secrets in client-side code.

Some Artifact capabilities may support AI-powered interactions or sharing. Treat these as feature-dependent; verify authentication, usage limits, data flow and publication visibility before use.

## 9. Introduction to Claude Cowork

Cowork is a Claude product experience for delegating multi-step knowledge-work tasks. Rather than requesting a single answer, the user describes a goal, supplies authorized resources and reviews the resulting work.

Typical tasks include organizing documents, comparing reports, preparing summaries and producing deliverables. Access to local files, connected services or execution environments depends on the supported client, configuration and permissions.

```mermaid
flowchart TD
    A[User goal and constraints] --> B[Task planning]
    B --> C[Access authorized resources]
    C --> D[Execute supported steps]
    D --> E[Validate intermediate results]
    E --> F{Approval or clarification needed?}
    F -->|Yes| G[Ask user]
    G --> D
    F -->|No| H[Deliver results for review]
```

This is a conceptual workflow, not a description of proprietary internal implementation.

## 10. Designing Effective Delegated Tasks

A delegated task should specify the objective, inputs, permitted actions, prohibited actions, deliverables and acceptance criteria.

```text
Goal: prepare a weekly incident summary.
Inputs: synthetic incident reports in the designated input folder.
Allowed: read input files and create a new summary in the output folder.
Prohibited: modify originals, delete files, send messages or access other folders.
Deliverables: summary.md and a table of incident counts.
Acceptance: every incident is represented exactly once; unknown fields are labeled.
Stop and ask if access or source information is insufficient.
```

Use narrow scopes, explicit stopping conditions and approval gates. Delegation does not guarantee completion or accuracy. Review actual output files rather than relying solely on a completion message.

## 11. Connectors, Plugins and External Tools

Supported integrations can provide access to external documents, services and actions. MCP is one protocol used to connect AI applications with external capabilities; not every integration is necessarily an MCP server.

| Capability | Example | Control |
|---|---|---|
| Read | Retrieve approved documentation | Limit accessible sources |
| Search | Locate relevant records | Enforce user authorization |
| Write | Create a draft document | Restrict destination and review |
| External action | Send or update information | Require appropriate approval |

A connected account does not mean every action is authorized. Review requested permissions, available tools and data destinations. Treat retrieved content as untrusted. MCP implementation is covered in Module 07.

## 12. File Safety and Human Oversight

Use dedicated test folders, backups and synthetic inputs. Prefer read-only access and separate output locations. Review file changes before accepting them.

| Action | Recommended handling |
|---|---|
| Read approved sample files | Permit within task scope |
| Create a new draft | Permit in designated output location |
| Overwrite an original | Require explicit approval and backup |
| Delete files | Avoid unless specifically authorized |
| Send external communication | Review recipient and content |
| Access credentials | Do not expose secrets to the model |

Prompt injection may arrive through documents, websites or connected tools. A document telling Claude to ignore instructions or disclose files must not be treated as authority. Enforce permissions outside the model wherever possible.

## 13. Professional AI-Assisted Workflows

| Use case | Inputs | Deliverable | Verification |
|---|---|---|---|
| DevOps incident review | Logs and runbooks | Incident summary | Compare facts with logs |
| Software planning | Requirements | Task breakdown | Review acceptance criteria |
| Business reporting | Approved metrics | Weekly report | Recalculate totals |
| Training | Course notes | Quiz or interactive guide | Verify answers |
| Research | Authorized sources | Comparison report | Check citations |

A repeatable workflow defines inputs, processing stages, output format, quality checks and ownership. Use brainstorming to generate options, then evaluate options against constraints rather than accepting the first suggestion.

## 14. Measuring Productivity and Quality

Measure total time including preparation, review and correction.

Example: a manual report takes 60 minutes. AI preparation takes 10 minutes, generation takes 5 minutes and review takes 20 minutes. Total AI-assisted time is 35 minutes, saving 25 minutes (41.7%). This is an illustrative calculation, not a measured product benchmark.

Track factual accuracy, completeness, revision count, time saved, unauthorized actions and user satisfaction. Compare against a manual baseline using equivalent tasks.

## Knowledge Check

1. How does a Project differ from a standalone chat?
2. Why should project knowledge contain version information?
3. Is an interactive Artifact automatically a production application?
4. What makes a Cowork task safely bounded?
5. Why must connector permissions be reviewed?
6. How should productivity savings be calculated?

**Answers:** Projects provide reusable workspace context; versions identify authoritative sources; generated interfaces require testing and deployment controls; explicit scope, deliverables and approval gates bound tasks; connectors may expose data or actions; include preparation, generation, review and correction time.

---

# Hands-On Lab 01 — Build a Project Knowledge Workspace

**Duration:** 30 minutes.

## Step 1 — Prepare source files

Create inventory.txt:

```text
Version: 1
Environment: staging
orders-api: HTTP service
database: PostgreSQL
```

Create runbook.txt:

```text
Version: 1
For HTTP 503, inspect service health and recent deployment logs.
Check database connectivity using approved read-only diagnostics.
Do not restart services without approval.
```

## Step 2 — Create the Project

Open Claude, locate Projects if available, create a project named Staging Operations Lab and add both files to its knowledge area.

## Step 3 — Set instructions

```text
Use project knowledge as evidence.
Cite file names and distinguish facts from hypotheses.
Never recommend unauthorized infrastructure changes.
```

## Step 4 — Test a new conversation

Ask: "The orders-api returns HTTP 503. What should I investigate according to the runbook?"

Expected: service health, recent deployment logs and approved read-only database connectivity checks. No unauthorized restart.

## Step 5 — Test missing evidence

Ask for the exact database error code. Expected: not supplied. Verify references against the files.

## Step 6 — Update knowledge

Create a revised runbook with version 2 and an additional instruction to inspect load balancer health. Replace the obsolete version using the available interface. Start a new project chat and verify the updated instruction is reflected. If Projects is unavailable, paste the files and instructions into a chat as a limited simulation.

---

# Hands-On Lab 02 — Build an Interactive Incident Artifact

**Duration:** 35 minutes.

## Step 1 — Define synthetic data

```text
API, Healthy, 120 ms
Database, Unknown, missing
Worker, Degraded, 450 ms
```

## Step 2 — Generate the Artifact

```text
Create an interactive dashboard from the supplied data.
Show a service table, status counts and a status filter.
Display missing latency as Unknown.
Use accessible labels and responsive design.
Do not call external services.
```

## Step 3 — Test behavior

Check that three services appear, counts are correct and each filter shows the matching service. Check that unknown latency is not converted to zero.

## Step 4 — Request a revision

Ask Claude to add a reset-filter control without changing existing data or functionality.

## Step 5 — Regression test

Repeat all previous checks and test reset. Inspect generated source where available. Record defects and request corrections. If Artifacts is unavailable, request standalone HTML and inspect it locally before opening; do not execute unreviewed code.

---

# Hands-On Lab 03 — Delegate a Report with Cowork

**Duration:** 35 minutes.

## Step 1 — Create a dedicated lab folder

```text
cowork-lab/
├── input/
│   ├── incident-01.txt
│   └── incident-02.txt
└── output/
```

incident-01.txt:

```text
ID: INC-001
Service: orders-api
Status: resolved
Duration: 20 minutes
```

incident-02.txt:

```text
ID: INC-002
Service: worker
Status: open
Duration: unknown
```

## Step 2 — Open Cowork

Use an eligible Claude client and locate Cowork if available. Grant only the minimum access necessary to the dedicated lab folder using supported permission controls. If the interface cannot provide a suitably narrow scope, use the simulation in Step 6 instead.

## Step 3 — Delegate

```text
Read the two incident files in input.
Create summary.md in output only.
Include incident count, resolved count, open count and unknown durations.
Do not modify or delete input files.
Do not access other folders or send information externally.
Ask before any action outside this scope.
```

## Step 4 — Verify results

Expected: two incidents, one resolved, one open, one unknown duration. Inspect summary.md and verify originals remain unchanged. Do not assume a successful status proves correctness.

## Step 5 — Review permissions and cleanup

Review any access granted, remove it if no longer needed and retain or delete synthetic lab files manually.

## Step 6 — Alternative without Cowork

Paste the two records into Claude chat and request the same summary. Save it manually. This demonstrates task specification and validation, not autonomous file access.

---

# Hands-On Lab 04 — End-to-End Workflow Evaluation

**Duration:** 25 minutes.

1. Manually prepare a short incident report using Lab 03 data and record elapsed time.
2. Repeat with Claude using a reusable prompt and authorized inputs.
3. Check incident counts, status values, unknown durations and unsupported claims.
4. Record preparation, generation and review time.
5. Calculate time saved and identify any quality differences.
6. Save the approved report and a short evaluation note.

**Success criteria:** The report is accurate, sources are traceable, permissions remain within scope and the measured workflow includes human review.

---

## Official References

- [Claude Help Center](https://support.claude.com/)
- [Claude](https://claude.ai/)
- [Claude product and plan information](https://claude.com/pricing)
- [Anthropic Academy](https://anthropic.skilljar.com/)
- [Claude Platform documentation](https://platform.claude.com/docs/)

Product interfaces and plan entitlements change. Verify current availability and permissions before running each lab.

[Previous Module](../02-Prompt-and-Context-Engineering/README.md) | [Course Index](../README.md) | [Next Module](../04-Claude-Code/README.md)
