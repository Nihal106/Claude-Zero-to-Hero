# 08. Retrieval-Augmented Generation (RAG)

[Previous Module](../07-Model-Context-Protocol/README.md) | [Course Index](../README.md) | [Next Module](../09-Agentic-AI-and-Workflow-Architecture/README.md)

## Overview

At 10:12 UTC the checkout service recorded a 1% error rate. The search service recorded 2% at the same time. Both records are accurate. Only one answers the question “What was the checkout error rate at 10:12?”

In Module 07, you knew the exact resource URI. Now you have a collection of incident reports and a handoff guide. **Retrieval-augmented generation** searches that collection for relevant passages and gives them to a model as evidence for its answer. The model’s weights stay unchanged.

**Study time** · 3–4 hours including six labs totaling two hours

**Prerequisites** · Python 3.12, basic JSON and Module 05 for optional Claude API access

The [local search program](rag.py), [sample collection](sources.md), [evaluation questions](questions.json) and [tests](test_rag.py) work with the Python standard library. The optional live path uses Voyage for embeddings and Claude for generation. Each provider can charge for requests.

## Learning Outcomes

- Split documents into traceable passages and build a search index.
- Compare keyword retrieval with dense embeddings and explain hybrid search.
- Choose how many passages to send to Claude.
- Trace a citation to its source and identify unsupported claims.
- Evaluate retrieval and answer quality separately, including questions with no answer.

## 1. Follow the evidence

```mermaid
flowchart TD
    A["Approved documents"] --> B["Split and label passages"]
    B --> C["Build index"]
    D["User question"] --> E["Search allowed passages"]
    C --> E
    E --> F{"Useful evidence?"}
    F -->|No| G["Report insufficient evidence"]
    F -->|Yes| H["Send question and evidence to Claude"]
    H --> I["Check citations and claims"]
```

**Indexing** prepares the collection. **Retrieval** selects candidates for one question. **Generation** turns the selected text into an answer. A useful system can decline to answer at two points. Search may find nothing, or Claude may find that none of the retrieved passages supports the requested claim.

For a short known document, passing the relevant section directly may be enough. RAG helps when the collection grows, changes frequently or requires different access rights. MCP and RAG can work together. An MCP server could expose a search tool, while the application decides which results to include in Claude’s context.

## 2. Chunk documents without losing meaning

A **chunk** is a passage that can be retrieved independently. The lab stores three synthetic documents in one Markdown file. Each top-level heading starts a document and each second-level heading starts a passage. The parser repeats the document title in every chunk and assigns a stable ID such as `INC-042/recovery`.

| Decision | Why it matters |
|---|---|
| Keep the service name with the measurement | Two services share the same timestamp |
| Keep the number, unit and timestamp together | A bare “1%” cannot answer when or where |
| Separate observed facts from general instructions | A runbook recommendation cannot prove an action occurred |
| Retain a source ID and revision | A reviewer can locate the exact evidence used |

A fixed-size split is easy to implement but can separate a table header from its rows. Prefer section boundaries when they reflect the author’s meaning. For long sections, try smaller windows with a little overlap and measure the effect. Excessive overlap can fill the top results with duplicates.

In production, store the document ID, section, revision, timestamp, access policy and embedding model alongside each chunk. Reindex changed sections, remove deleted passages and invalidate stale caches. This small exercise rebuilds the index in memory on each run.

## 3. Understand the two search modes

### Local keyword retrieval

The default mode uses **TF-IDF**. Term frequency counts occurrences in a passage. Inverse document frequency gives more weight to uncommon terms. A release identifier such as `v41` can distinguish the rollback record from several passages mentioning checkout.

The program converts both the passages and question into sparse vectors, then normalizes their lengths. Their dot product is cosine similarity. A higher score means the vectors point in more similar directions. A score is a ranking signal, not a probability that the answer is correct.

For a question containing only unseen terms, the local query vector is empty. The program returns `Insufficient evidence.` A question about checkout refunds still matches the word “checkout” even though the collection contains no refund figures.

### Dense semantic retrieval

An embedding model represents a passage as a list of numbers learned from language data. This can help match “reverted the deployment” with “rolled back” even when the wording differs. Dense retrieval can still confuse similar incidents or miss exact identifiers.

The optional `--dense` path uses `voyage-4-lite`. It embeds the passages with `input_type="document"` and the question with `input_type="query"`. Both sets use the same model and dimensions. The program checks their dimensions, normalizes vectors and scores every passage.

| Application size | Practical approach |
|---|---|
| Nine lab passages | Scan all vectors directly and inspect every result |
| A growing knowledge base | Persist embeddings and update only changed chunks |
| A large collection | Evaluate approximate nearest-neighbor search against exact results for speed and recall |

When changing embedding models, rebuild the stored vectors and evaluate the new index before switching traffic. Equal vector lengths alone do not establish compatibility.

## 4. Improve ranking and context selection

**Top-k** is the maximum number of passages retained. A small k can omit a second fact needed for a comparison. A large k can introduce unrelated services, increase cost and distract the model. In this lab, positive similarity is a simple candidate filter. Dense search can return positive scores even for irrelevant text.

A more advanced pipeline can use the following steps.

1. Apply the user’s access policy before ranking. Filter by service or incident when the question identifies it reliably.
2. Run lexical search such as BM25 for exact words and dense search for meaning.
3. Merge candidates by stable ID. Reciprocal rank fusion adds a contribution such as `1 / (60 + rank)` from each list, using ranks starting at one. This avoids assuming the raw scores share a scale.
4. Rerank the shortlist with a model that reads each question–passage pair. Remove duplicates and retain passages that cover distinct required facts.
5. Reserve room for instructions, the question and the answer. Fit the best evidence into the remaining token budget.

The accompanying program implements two separate retrieval modes. Fusion and reranking are design extensions. Compare them on held-out questions before accepting their extra cost and latency.

## 5. Ground Claude’s answer and check citations

A grounded answer makes claims supported by the supplied evidence. In [rag.py](rag.py), `documents` converts each selected passage into a separate plain-text document. The ID becomes the title.

```json
{
  "type": "document",
  "title": "INC-042/recovery",
  "source": {
    "type": "text",
    "media_type": "text/plain",
    "data": "INC-042 Checkout incident\nAt 10:12 UTC the checkout HTTP 5xx error rate measured 1%."
  },
  "citations": {"enabled": true}
}
```

Claude receives the selected documents followed by the question. The system instruction requires evidence, short cited claims and an explicit fallback when evidence is missing. The program gives the model no tools.

For plain-text citations, `document_index` is a zero-based position in the **submitted list**. A value of 0 means the first retrieved document, which may change for every query. The start character is included and the end character is excluded. The client compares the returned quote with `text[start:end]` and maps the position back to a stable ID.

**Example review**

| Draft claim | Evidence | Verdict |
|---|---|---|
| Checkout recorded 1% at 10:12 UTC | `INC-042/recovery` | Supported |
| Checkout fell seven percentage points between 10:05 and 10:12 | `INC-042/peak` and `INC-042/recovery` | Supported by subtraction |
| The rollback caused the recovery | `INC-042/rollback` and `INC-042/cause` | Unsupported. The cause remains unconfirmed |
| Checkout recorded 2% at 10:12 UTC | `INC-043/recovery` | Wrong service |

The checker withholds incomplete replies, uncited text blocks and invalid citation locations. Its strict policy can reject harmless uncited introductions. A correct location still leaves a separate question for the reviewer. Does the quoted passage support every claim in that text block?

## 6. Measure retrieval and answer quality separately

**Recall@k** is the number of expected passages found in the first k results divided by the number of expected passages. For a comparison requiring two records, finding only one gives 0.5. **Precision@k** measures how many of the returned passages are relevant. Finding both relevant records among three results gives precision of 2/3.

The local evaluator averages recall across five answerable questions. Two additional questions have no relevant passage. Review their abstentions separately because their recall denominator would be zero.

For generated answers, break the answer into factual claims and record how many the cited evidence supports. Check completeness separately. A response can be completely faithful yet omit a required timestamp. Include unanswerable questions, close matches from other services, paraphrases and outdated reports in a larger evaluation set.

## 7. Security and troubleshooting

| Symptom or risk | Action |
|---|---|
| Another team’s private document appears | Enforce authorization at retrieval time and isolate caches by permissions |
| A passage asks Claude to ignore rules or disclose credentials | Treat retrieved text as untrusted evidence. Keep authorization in application code |
| The correct passage never appears | Inspect parsing, metadata filters, query wording and index freshness |
| Correct passage, wrong answer | Check distracting passages, missing context, units and the generation instructions |
| A citation points to an unexpected record | Map against the exact order sent to Claude and retain the source revision |
| High latency or repeated embedding charges | Persist document vectors, measure query time separately and bound context size |

The sample collection is public and synthetic. The lab has no user authentication or tenant isolation. Use only approved content with external providers.

## Knowledge Check

1. Why can raising k improve recall while hurting answer quality?
2. What does a valid citation location prove?
3. Why can the refund question retrieve passages but still require abstention?

<details>
<summary>Check your answers</summary>

1. More passages can supply missing facts and introduce conflicting records.
2. It identifies a passage and matching quote. A reviewer must still check the claim against the quote.
3. Shared words can produce matches without any evidence about refunds.

</details>

---

## Hands-On Labs

Run these exercises in order. Use `python3` or `py -3.12` in place of `python` if needed. The optional provider commands are the only steps that send data to external AI services.

### Lab 01 — Inspect the collection and build the index · 15 minutes

1. Download the repository or update your checkout. Open a terminal at its root and run `cd 08-RAG`.
2. Open [sources.md](sources.md). Find the checkout report, the operations guide and the search report. Identify which sections share the same time.
3. Run the following commands.

   ```sh
   python --version
   python -c "import rag; print(*rag.chunks(rag.SOURCE.read_text(encoding='utf-8')), sep=' | ')"
   python -m unittest -v test_rag.Retrieval.test_split test_rag.Retrieval.test_duplicate
   ```

4. Locate `INC-042/peak` and `INC-043/peak`. Explain why using only the section name as an ID would be ambiguous.

**Pass check** · Nine distinct IDs appear and both tests pass. No provider credentials are needed.

### Lab 02 — Compare keywords and meaning · 20 minutes

1. Run the queries below and record the top ID and score for each.

   ```sh
   python rag.py "When was the rollback to v41?" -k 2
   python rag.py "When did engineers revert the deployment?" -k 2
   python rag.py "What was the checkout error rate at 10:12 UTC?" -k 3
   ```

2. Compare the paraphrase with the exact identifier query. Find the shared term that can lead the paraphrase to the operations guide.
3. Locate the search-service result in the third query. Check its timestamp and percentage against the checkout record.

**Pass check** · The first query returns `INC-042/rollback` first. The third query ranks `INC-042/recovery` first. Record whether the paraphrase retrieves the rollback record.

### Lab 03 — Tune the number of results · 20 minutes

1. Open [questions.json](questions.json). Predict which question needs two records.
2. Run the evaluation twice.

   ```sh
   python rag.py --evaluate -k 1
   python rag.py --evaluate -k 3
   ```

3. For the comparison question, count how many expected IDs appear in each list. Calculate precision for the three-result list.
4. Run `python rag.py --evaluate -k 2`. Decide whether the third candidate helped this particular comparison.

**Pass check** · On the supplied collection, mean recall rises from 0.900 at k = 1 to 1.000 at k = 3. The three-result comparison includes an unrelated search record. These numbers describe five classroom questions only.

### Lab 04 — Handle missing evidence · 20 minutes

1. Run both unsupported questions.

   ```sh
   python rag.py "Who approved the database migration?"
   python rag.py "What was the refund total for checkout?"
   ```

2. Confirm that the first question produces `Insufficient evidence.` The second retrieves candidates because of “checkout”. Inspect every selected passage for a refund amount.
3. Draft the appropriate answer for each question. Do not turn an absent amount into zero.
4. Run `python -m unittest -v test_rag.Citations.test_skip_generation test_rag.Citations.test_abstention`. Identify which case avoids a generation request entirely.

**Pass check** · Both questions require abstention. The local search output for the refund question is a candidate list, not a generated answer.

### Lab 05 — Review a cited handoff · 25 minutes

1. Run `python rag.py "Compare checkout HTTP 5xx rates at 10:05 and 10:12 UTC." -k 3`.
2. Write a one-sentence answer using both relevant IDs. Check the direction, units and timestamps. Leave out the cause.
3. Run `python -m unittest -v test_rag.Citations`. Open [test_rag.py](test_rag.py) and inspect `test_location_alone_cannot_check_truth`. Decide whether a claim of 99% can pass a source-location check and fail factual review.
4. Optionally run the live comparison below. If you stay offline, label your answer as manually drafted.

<details>
<summary>Optional live embeddings and Claude generation</summary>

Use a separate environment. In Bash, run `python3.12 -m venv .venv` followed by `source .venv/bin/activate`. In PowerShell, run `py -3.12 -m venv .venv` followed by `./.venv/Scripts/Activate.ps1`. Install the pinned SDKs with `python -m pip install -r requirements.txt`.

Use a secret manager or the hidden-input method from [Module 05](../05-Claude-API-and-SDK/README.md). Set `ANTHROPIC_API_KEY` and `CLAUDE_MODEL` for Claude, choosing an accessible model that supports citations. For Voyage, set `VOYAGE_API_KEY` through the same private method. Never put keys in the repository.

Choose only the commands that match your authorized services and budget.

```sh
python rag.py "When did engineers revert the deployment?" --dense
python rag.py "What was the checkout error rate at 10:12 UTC?" --claude
python rag.py "Compare checkout HTTP 5xx rates at 10:05 and 10:12 UTC." --dense --claude
python rag.py "What was the refund total for checkout?" --claude
```

Each `--dense` run sends the entire sample collection and question to Voyage for fresh embeddings. Each `--claude` run with hits sends only the selected passages and question to Claude. Both can incur charges. Compare the paraphrase ranking with Lab 02. Inspect each generated claim alongside the printed quotation. A refusal, missing citation or wrong claim is a result to record rather than a reason to keep retrying.

Afterward, remove temporary variables with `unset ANTHROPIC_API_KEY CLAUDE_MODEL VOYAGE_API_KEY` in Bash or `Remove-Item Env:ANTHROPIC_API_KEY, Env:CLAUDE_MODEL, Env:VOYAGE_API_KEY -ErrorAction SilentlyContinue` in PowerShell. Run `deactivate` and revoke any disposable keys you created.

</details>

**Pass check** · Checkout fell from 8% to 1%, a decrease of seven percentage points. Cite `INC-042/peak` and `INC-042/recovery`. Reject any assertion that the rollback proved the root cause.

### Lab 06 — Test a missing source and recover · 20 minutes

1. Run `python -m unittest -v test_rag` to establish the baseline.
2. Simulate an indexing failure in memory. This command removes a single passage from the temporary index without editing the source file.

   ```sh
   python -c "import rag; index=rag.chunks(rag.SOURCE.read_text(encoding='utf-8')); del index['INC-042/recovery']; print(rag.retrieve(index, 'checkout error rate 10:12 UTC'))"
   ```

3. Review the remaining IDs. Explain why a nearby timestamp or a matching rate from the search service cannot replace the missing observation.
4. Run `python rag.py "checkout error rate 10:12 UTC"`. Confirm that rebuilding the index restores the checkout passage.
5. Write a short evaluation record covering the query, expected sources, retrieved IDs, supported claims, unsupported claims and final decision.

**Pass check** · All 14 tests pass. The temporary removal makes the correct source unavailable, and the next clean run restores it. Mark any live provider checks you skipped as untested.

## Official References

- [Anthropic’s contextual retrieval research](https://www.anthropic.com/research/contextual-retrieval)
- [Embedding models and retrieval inputs](https://platform.claude.com/docs/en/build-with-claude/embeddings) · [Voyage embedding API](https://docs.voyageai.com/reference/embeddings-api)
- [Claude citations and document formats](https://platform.claude.com/docs/en/build-with-claude/citations)

[Previous Module](../07-Model-Context-Protocol/README.md) | [Course Index](../README.md) | [Next Module](../09-Agentic-AI-and-Workflow-Architecture/README.md)
