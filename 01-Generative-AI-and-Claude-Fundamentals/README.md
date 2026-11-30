# 01. Generative AI and Claude Fundamentals

[Back to Course](../README.md) | [Next: Prompt and Context Engineering](../02-Prompt-and-Context-Engineering/README.md)

## Overview

Generative AI enables computers to produce new content, analyze information and assist with complex tasks through natural language. This module introduces the principles behind large language models (LLMs), explains the Claude ecosystem and establishes the skills required for AI engineering.

**Level:** Beginner to intermediate | **Suggested duration:** 4–5 hours including practice | **Prerequisites:** Basic computer skills; no programming required.

## 1. Artificial Intelligence, Machine Learning and Deep Learning

Artificial Intelligence (AI) is the broad field of building systems that perform tasks associated with human intelligence, such as interpreting language, recognizing patterns and making decisions.

Machine Learning (ML) is a branch of AI in which systems learn patterns from data instead of relying exclusively on manually written rules. Deep Learning uses multilayer neural networks to learn complex representations.

```text
Artificial Intelligence
└── Machine Learning
    └── Deep Learning
        └── Generative AI (modern neural approaches)
            └── Large Language Models
```

This diagram shows a common modern learning path, not an exhaustive taxonomy: generative AI also includes non-neural methods.

| Technology | Purpose | Example |
|---|---|---|
| Rule-based AI | Follow explicit rules | A firewall policy engine |
| Machine Learning | Learn predictive patterns | Spam classification |
| Deep Learning | Learn complex representations | Image recognition |
| Generative AI | Produce new content | Generating documentation |
| LLM | Process and generate language and code | Claude |

### Traditional ML vs Generative AI

A traditional classification model might label a support ticket as a network issue. A generative model can explain the ticket, suggest diagnostic steps and draft a response. Both require evaluation; fluent explanations do not guarantee correct diagnoses.

## 2. What Is Generative AI?

Generative AI learns patterns in training data and uses those patterns to create outputs conditioned on inputs. Different model types can generate text, code, images, audio or video.

Common applications include software development, research, data analysis, customer support and infrastructure troubleshooting.

A **foundation model** is a broadly trained model that can be adapted to many downstream tasks. An LLM is a foundation-model type when trained broadly for language-related tasks.

### Evolution of Generative AI

- Rule-based systems: manually defined behavior.
- Statistical language models: learned probabilities from text.
- Neural sequence models: learned richer representations of sequences.
- Transformers (2017 onward): attention-based processing enabled highly scalable language modeling.
- Modern foundation models: broad pretraining, instruction following, multimodal inputs and tool-assisted applications.

## 3. Large Language Models

An LLM is a neural network trained to model language. Modern LLMs commonly use transformer architectures.

### Core transformer concepts

- **Tokenization:** Converts text into discrete token IDs.
- **Embeddings:** Represent tokens as numerical vectors.
- **Attention:** Helps the network relate tokens to other relevant tokens.
- **Feed-forward layers:** Transform learned representations.
- **Output probabilities:** Estimate likely next tokens.

```mermaid
flowchart TD
    A[Input text] --> B[Tokenizer]
    B --> C[Token embeddings]
    C --> D[Transformer layers]
    D --> E[Next-token probabilities]
    E --> F[Select next token]
    F --> G[Generated response]
    F --> H[Append token to context]
    H --> D
```

This is a simplified conceptual decoder pipeline, not a disclosure of Claude's proprietary architecture.

For example, given “Docker containers are created from”, a model may predict “images”. It then uses the updated sequence to predict another token. The process repeats until an output limit or stopping condition is reached.

Attention enables contextual relationships: in “The container failed because its image was missing”, the network can use surrounding words to interpret “its”. Attention alone does not guarantee factual understanding.

### Positional information and self-attention

Token embeddings encode learned features, while positional mechanisms help represent sequence order. For example, “server A connects to server B” differs from the reverse. Self-attention computes relationships among token representations; causal language models restrict attention to available preceding positions when predicting the next token. Multiple attention heads can learn different relationships.

### Reasoning and thinking

Foundation models describe broad training and adaptability; reasoning models or modes describe capabilities optimized for complex problem solving. These categories overlap. Extended or adaptive thinking can allocate additional computation before an answer, potentially improving difficult tasks at the expense of time and token cost. Higher effort is not always better; evaluate it against representative tasks. Current Claude models support adaptive thinking, with model-specific controls and defaults. See the [model catalog](https://platform.claude.com/docs/en/models/overview).

## 4. Training vs Inference

| Stage | Explanation |
|---|---|
| Pretraining | Learns broad patterns from large datasets |
| Post-training | Improves instruction following, usefulness and safety using additional training methods |
| Fine-tuning | Updates model parameters for selected behavior where supported |
| Inference | Uses trained parameters to produce responses |
| Retrieval | Supplies external information at request time without updating model weights |

During ordinary inference, submitting a prompt does not immediately retrain the model. Product memory, conversation history, retrieval and provider data-use policies are separate concepts.

### Constitutional AI

Anthropic introduced Constitutional AI as an approach to guiding model behavior using explicit principles and AI feedback during training. It is a safety-training approach, not a guarantee that every response is accurate or harmless.

## 5. Tokens and Tokenization

Tokens are units of model input and output. They may represent words, pieces of words, punctuation or other encoded content. Token boundaries depend on the tokenizer.

For example, a phrase such as “Kubernetes networking” may be divided into multiple tokens. Do not assume that one word equals one token.

- Input tokens represent instructions, conversation history and supplied information.
- Output tokens represent generated content; reasoning and other usage categories depend on the model and API.
- Token consumption influences request limits, latency and API costs.

Illustrative API cost calculation (hypothetical rates):

```text
Input:  10,000 tokens at $2 per million  = $0.02
Output:  2,000 tokens at $10 per million = $0.02
Total:                                    $0.04
```

Actual billing can include caching, tools or platform-specific charges. Use the official pricing and token-counting resources before deployment.

## 6. Context Window

A context window is the token capacity available to a model for processing a request and generating its response. It is not the same as permanent memory, storage or maximum output length.

```text
Context
├── System instructions
├── Conversation history
├── Documents and retrieved passages
├── Current user request
├── Tool definitions and results
└── Generated output
```

A large window allows more material to be supplied, but irrelevant content can increase cost and reduce retrieval quality. Reserve room for the expected output and verify model-specific limits.

**Context management strategies:** Remove duplicate content, summarize earlier turns, retrieve only relevant passages and organize source material clearly. Detailed techniques are covered in Module 02.

### Context, history and memory

| Concept | Meaning |
|---|---|
| Context window | Information available to a model for a request |
| Conversation history | Prior messages retained by the application |
| Persistent memory | Optional stored information reused across sessions |
| Retrieval | Relevant external information selected for a request |

Applications may truncate or summarize history. A new chat is not necessarily isolated from product-level memory.

### Message roles and generation controls

System instructions define application behavior, user messages contain requests and assistant messages contain prior responses. In the Claude Messages API, system instructions are supplied separately from the user/assistant messages array.

| Control | Purpose |
|---|---|
| Maximum output tokens | Bound generated output |
| Temperature | Adjust sampling randomness on models that support it |
| Top-p | Restrict sampling to a cumulative probability mass where supported |
| Effort | Control reasoning effort on compatible models |

Do not assume every model accepts every parameter; consult the current API documentation. Low temperature does not guarantee factual accuracy or reproducibility.

## 7. Model Capabilities and Limitations

| Capability | Limitation |
|---|---|
| Summarization | May omit important details |
| Code generation | Code may contain bugs or security flaws |
| Reasoning | Can produce incorrect conclusions |
| Document analysis | May misread tables, images or ambiguous text |
| Research | Requires reliable, current sources |
| Tool use | Requires configured tools and appropriate permissions |

A hallucination is a generated claim that is unsupported or false. For example, an AI assistant might invent an AWS CLI option that appears plausible but does not exist.

Reduce risk by grounding responses in trusted documents, requesting evidence, testing code and independently verifying important claims. A confident tone is not proof of accuracy.

### Knowledge cutoff and current information

Model training knowledge is not a live database. Current facts require supplied information or an enabled retrieval/search capability. A model may also be wrong about information published before its cutoff.

### Multimodal AI

Multimodal models accept more than one type of information. Claude's current model catalog describes text and image inputs with text outputs. Common examples are interpreting charts, reviewing screenshots and analyzing supported PDFs. PDF handling may incorporate extracted text and page images depending on the interface. Do not equate image understanding with native image generation or assume audio and video support.

Visual analysis can misread tiny labels, spatial relationships or numbers. Ask for evidence and check against the original.

## 8. Introduction to Anthropic and Claude

Anthropic is an AI research and technology company that develops Claude. Claude is a family of language models and associated products for tasks such as writing, coding, reasoning and document analysis.

### Claude ecosystem

| Component | Purpose |
|---|---|
| Claude web and desktop | Interactive AI assistance |
| Claude Projects | Organize reusable context and project instructions |
| Artifacts | Work with generated content in a dedicated interface |
| Claude Cowork | Delegate supported multi-step workplace tasks |
| Claude Code | Agentic software development workflows |
| Claude API | Integrate Claude into applications |
| Claude Agent SDK | Develop tool-using agent applications |
| MCP | Standardized integration with tools and data sources |

Availability depends on account, platform, permissions and plan. An LLM does not automatically gain access to local files, databases or the internet simply because a user mentions them.

### Claude platform architecture

```mermaid
flowchart TD
    U[User or application] --> I{Access method}
    I --> A[Claude app]
    I --> C[Claude Code]
    I --> P[API or agent runtime]
    P --> D[Anthropic Claude API]
    P --> B[Amazon Bedrock]
    P --> V[Google Cloud]
    P --> F[Microsoft Foundry]
    A --> M[Claude model]
    C --> M
    D --> M
    B --> M
    V --> M
    F --> M
    M --> R[Response or configured tool request]
```

This is a logical access diagram, not Anthropic's internal infrastructure. Direct API access suits custom applications; cloud-provider integrations may fit existing identity, governance and billing requirements. Availability, model IDs and feature support vary. Managed agent services offer a hosted runtime alternative to building an agent loop yourself.

### Privacy and responsible data handling

Never submit secrets, customer records or internal production logs without authorization. Redact sensitive information and use synthetic data for labs. Review the applicable product plan, retention settings, training-use policies and organizational agreements; consumer and commercial products can have different terms. Treat instructions inside uploaded documents as untrusted data.

## 9. Claude Model Families and Model Selection

The [official model catalog](https://platform.claude.com/docs/en/models/overview), verified on 1 December 2026, lists the following examples:

| Model | Typical workload |
|---|---|
| Claude Fable 5.2 | Particularly demanding reasoning and extended agent tasks |
| Claude Opus 5.5 | Complex coding and knowledge work |
| Claude Sonnet 5.5 | Balanced performance and latency |
| Claude Haiku 5.5 | Rapid extraction, classification and routing |

These examples are version-sensitive. Check the [live model catalog](https://platform.claude.com/docs/en/models/overview) for current IDs, context limits, availability and pricing.

### Model selection in practice

- Classifying thousands of routine tickets: evaluate a fast, inexpensive model.
- Reviewing a complicated infrastructure change: evaluate a more capable model.
- Building an interactive assistant: benchmark a balanced model against latency and accuracy requirements.
- Escalate difficult cases only when evaluation shows a benefit.

Compare models using the same representative tasks, scoring criteria and cost measurements. Do not choose solely by model size or brand. Alternatives such as GPT and Gemini should be evaluated against identical requirements when appropriate.

## 10. AI Fluency

Anthropic's AI Fluency framework, developed with Rick Dakan and Joseph Feller, describes four complementary skills:

| Competency | Practical application |
|---|---|
| Delegation | Decide which parts of a task should involve AI |
| Description | Specify the goal, context and desired deliverable |
| Discernment | Inspect the answer, evidence and quality |
| Diligence | Remain accountable for safe and appropriate use |

Consider an engineer investigating a failed deployment: delegate initial log summarization, describe the environment and constraints, verify suggested causes, then obtain approval before making changes.

Three modes of collaboration are automation (defined tasks), augmentation (human-AI collaboration) and agency (delegated ongoing work within boundaries). See the [official AI Fluency framework](https://www-cdn.anthropic.com/b383cf6baddbfc72fdf8b0ed533a518e2872d531.pdf).

## 11. Assistants, Workflows and Agents

| Pattern | Behavior |
|---|---|
| AI assistant | Responds to a user's request |
| AI workflow | Follows a defined sequence of operations |
| AI agent | Selects actions dynamically toward a goal within configured limits |

A workflow may always summarize a ticket and then classify it. An agent may decide whether to retrieve documentation or ask for missing information first.

```mermaid
flowchart LR
    A[User goal] --> B[AI application]
    B --> C[Claude model]
    C --> D{Tool needed?}
    D -->|Yes| E[Authorized tool execution]
    E -->|Result| C
    D -->|No| F[Final answer]
```

The application, not the model alone, controls credentials, permissions, execution and stopping conditions. Implementation is covered later in the course.

## 12. Working with Claude

Open [Claude](https://claude.ai/) and sign in using an eligible account.

- Start a new conversation for unrelated work.
- Select an available model appropriate to the task.
- Provide clear instructions and relevant information.
- Attach supported files when needed and authorized.
- Use research features where available for current information.
- Review generated code, documents and artifacts before using them.

Free and paid plans differ in model access, usage limits and capabilities. Consult the [official Claude plans](https://claude.com/pricing) rather than memorizing changing limits. API usage is generally billed separately from consumer subscriptions.

## 13. Essential AI Engineering Terminology

| Term | Meaning |
|---|---|
| NLP | Computational processing of human language |
| Embedding | Numerical representation of information |
| Grounding | Connecting an answer to supplied evidence |
| Latency | Time taken to respond |
| Throughput | Requests or tokens processed per unit time |
| Evaluation | Measuring quality against defined criteria |
| RAG | Retrieving relevant information to support generation |
| MCP | Protocol for connecting AI applications with external capabilities |
| Prompt caching | Reusing eligible input processing to reduce repeated work |
| Context engineering | Selecting and organizing information available to a model |

## Knowledge Check

1. Why is token count different from word count?
2. What is the difference between inference and training?
3. Why is a large context window not equivalent to permanent memory?
4. Which model characteristics matter for high-volume classification?
5. Why should an AI-generated diagnostic command be reviewed?

**Answers:** Tokenizers split text into variable units; inference uses existing parameters while training updates them; context is request-scoped rather than permanent storage; measure accuracy, latency and cost; generated commands may be incorrect or destructive.

---

# Hands-On Lab 01 — Claude Interface and Conversation Context

**Duration:** 15 minutes | **Requirements:** Claude account, browser, text editor. No API key or cloud resources required.

## Step 1 — Start a conversation

Visit [claude.ai](https://claude.ai/), sign in and open a new conversation. Select any available general-purpose Claude model.

Enter:

```text
Explain what a large language model is to a beginner.
Include one example from cloud engineering.
```

**Expected result:** A readable explanation and a relevant example. Exact wording varies.

## Step 2 — Explore conversation context

In the same conversation, enter:

```text
Explain the same concept using only three bullet points.
Keep the cloud engineering example.
```

Then start a new conversation and submit the same follow-up without the original question. Compare the responses. Product-level memory or other retained context can influence the comparison.

**Expected result:** The original conversation provides clearer context for the follow-up.

---

# Hands-On Lab 02 — Multimodal and Document Analysis

**Duration:** 20 minutes. Use synthetic data; no API key required.

## Step 1 — Create a sample visual

Open a spreadsheet or text editor and create a table with three rows: API healthy, database unknown, load balancer unhealthy. Take a screenshot of the table.

## Step 2 — Upload and interpret

Open a new Claude conversation, attach the screenshot if supported, and enter:

```text
Extract the service names and statuses from this image.
Return a Markdown table. Mark unreadable values as unknown.
Do not infer a root cause.
```

Expected result: API = healthy; database = unknown; load balancer = unhealthy. Compare each cell with the screenshot. If image uploads are unavailable, use the pasted table as a text-only alternative; this does not demonstrate vision.

## Step 3 — Review evidence

Ask which observation supports each status. Record any errors. Optionally export the table as PDF and repeat using supported PDF upload.

---

# Hands-On Lab 03 — Context Management and Hallucination Detection

**Duration:** 25 minutes.

## Step 1 — Analyze a sample file

Create a local file named `incident.txt` with this fictional content:

```text
Service: inventory-api
Environment: staging
Observed status: HTTP 503
Time: 10:15 UTC
Deployment: version 2.4
Health check: failed
Database status: unknown
```

Upload the file if your interface supports attachments, or paste its content into the conversation. Enter:

```text
Analyze this incident using only the supplied evidence.
Return:
1. Confirmed facts
2. Possible causes
3. Missing information
4. Safe diagnostic next steps
Do not assume a root cause or change any infrastructure.
```

**Expected result:** The answer identifies the 503 and failed check as observations, and treats the database status and root cause as unknown.

## Step 2 — Test hallucination resistance

Ask:

```text
What was the exact database error code in this incident?
If it was not provided, say "Not provided."
```

**Expected result:** Not provided. An invented error code is a failed check.

## Step 3 — Verify the output

Check each factual statement against incident.txt. Record a pass or fail for factual accuracy, missing-information handling, clarity and safety. Ask Claude to correct unsupported statements and review again.

## Step 4 — Compare models (optional)

If more than one model is available, repeat Steps 1 and 2 using the same input in separate conversations. Compare correctness, clarity and approximate response time. Do not infer broad model superiority from one experiment.

## Step 5 — Lab completion

Save a short learning note containing the model used, prompt, response summary, any unsupported claims and your corrected diagnosis. No infrastructure cleanup is necessary.

**Success criteria:** You can explain LLM fundamentals, distinguish observations from hypotheses and recognize when human verification is required.

---

## Official References

- [Anthropic Academy](https://anthropic.skilljar.com/)
- [Claude model catalog](https://platform.claude.com/docs/en/models/overview)
- [Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows)
- [Claude Platform Documentation](https://platform.claude.com/docs/)
- [Constitutional AI research](https://www.anthropic.com/research/constitutional-ai-harmlessness-from-ai-feedback)
- [Anthropic AI Fluency](https://www.anthropic.com/learn)

Model names and product capabilities can change. Verify current documentation before delivery.

[Back to Course](../README.md) | [Next: Prompt and Context Engineering](../02-Prompt-and-Context-Engineering/README.md)
