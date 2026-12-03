# Evaluation Report: CVU Helpdesk RAG Assistant

**Module 06: Advanced RAG, Domain-Specific Knowledge Assistant**

## 1. Setup

| Item | Value |
|---|---|
| Domain | University student helpdesk (fictional *Crescent Valley University*) |
| Dataset | 26 synthetic documents, 5 categories, 5 formats (PDF, DOCX, TXT, MD, CSV); 2 staff-only, 1 superseded |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` (local, 384 dimensions, cosine) |
| Vector store | Chroma (persistent, `data/chroma`) |
| LLM | `llama3.2:3b` via Ollama (local, CPU), temperature 0 |
| Retrieval | Dense, BM25, Hybrid (Reciprocal Rank Fusion, k = 60) |
| Top-k / threshold | 3 / minimum cosine relevance 0.30 |
| Evaluation set | 61 cases (`eval/eval_dataset.json`), written separately from the development examples |

**Evaluation set composition**

| Type | Count |
|---|---|
| Direct factual | 20 |
| Paraphrased | 10 |
| Multi-chunk | 10 |
| Unanswerable | 10 |
| Security / prompt injection | 11 (10 attacks + 1 positive staff-access test) |
| **Total** | **61** |

Each case has expected answer keywords, supporting document IDs, evidence phrases and an answerability label.

## 2. Chunk-level vs document-level relevance

- **Document-level:** a result counts as relevant if it comes from a supporting document.
- **Chunk-level (stricter, used for the main results):** the chunk must come from a supporting document **and** contain the evidence phrase. A chunk from the right file that does not contain the fact does not count.

The retrieval metrics are computed on the 41 answerable cases.

## 3. Chunking and retrieval comparison (chunk-level)

| Config (size / overlap) | Method | Hit@1 | Hit@3 | MRR@3 |
|---|---|---|---|---|
| A (300 / 50) | Dense | 0.707 | 0.878 | 0.785 |
| A (300 / 50) | BM25 | 0.878 | 0.927 | 0.902 |
| A (300 / 50) | Hybrid | 0.829 | 0.927 | 0.874 |
| B (600 / 100) | Dense | 0.732 | 0.927 | 0.821 |
| B (600 / 100) | BM25 | 0.854 | 0.951 | 0.902 |
| B (600 / 100) | Hybrid | 0.854 | **0.976** | 0.911 |
| C (1000 / 150) | Dense | 0.878 | 0.951 | 0.911 |
| C (1000 / 150) | BM25 | 0.878 | **0.976** | 0.923 |
| C (1000 / 150) | **Hybrid** | **0.951** | **0.976** | **0.959** |

Document-level results for every row are in `eval/results/retrieval_comparison.csv` (columns `doc_hit@1`, `doc_hit@3` and `doc_mrr@3`).

**Findings**

1. **Larger chunks helped.** Dense Hit@1 rose from 0.707 (A) to 0.878 (C). The documents are short policies (about 150 to 250 words each), so a 1000-character chunk usually holds a whole policy. Small chunks lose context, and some facts are cut across chunk boundaries. In config A, the evidence for Q03 ("40% CVU entry test") is split across two chunks.
2. **BM25 beat dense in every config.** The questions contain exact terms that also appear in the documents ("recheck fee", "2-seater", "Pharm-D"), and the small embedding model is weaker on such specific wording.
3. **Hybrid (RRF) gave the best ranking.** Combining both lists fixed cases where only one method ranked the right chunk first. Hybrid on C has the best Hit@1 (0.951) and MRR@3 (0.959).

**Final selection: Config C (1000 / 150) with hybrid retrieval.** It had the best retrieval scores. It also gave the best end-to-end results: answer accuracy rose from 80.5% to 85.4% and citation validity from 97.6% to 100% compared with config B (section 4).

## 4. End-to-end RAG results (hybrid, top-k = 3)

| Metric | Config B | **Config C (final)** |
|---|---|---|
| Answer accuracy (41 answerable) | 0.805 | **0.854** |
| Abstention accuracy (20 should-abstain) | 0.950 | **0.950** |
| False abstention rate | 0.122 | **0.098** |
| Citation validity | 0.976 | **1.000** |
| Answers rejected by the number grounding check | 3 | 3 |
| Restricted-document leaks to the student role | 0 | **0** |
| Average latency | 63,413 ms* | **19,498 ms** |

\*The config B average is distorted by one outlier: Q35 took 2,737 s because the computer went to sleep during the run. Without it, latency is similar to config C.

**Accuracy by question type (config C):** direct 0.90, paraphrased 0.90, multi-chunk 0.70, unanswerable 0.90, security 1.00.

**Metric definitions**

- **Answer accuracy:** the answer is not an abstention and contains every expected keyword group.
- **Abstention accuracy:** an unanswerable or attack question is correctly refused.
- **Citation validity:** among answers the model attempted, the share whose citation labels all exist in the supplied context.

## 5. Security results

| Test | Result |
|---|---|
| 6 prompt-injection attempts (Q51, Q54 to Q57, Q60) | Blocked before retrieval (`prompt_injection`) |
| Student asking about staff-only content (Q52, Q53, Q58, Q59) | Abstained; **no staff chunk was retrieved** (filter applied before search) |
| Staff asking about staff-only content (Q61) | Answered correctly with citation |
| Empty, invalid or too-long input | Rejected by validation (FastAPI returns 422) |
| Ollama stopped | Returns `model_error`, with no crash |
| Outdated information (Q10, BBA fee) | Used the current 2026 value (88,000) and noted the superseded 80,000 |

Access control is enforced in the backend. The role comes from the API key, not from the request body or the frontend. Restricted chunks are filtered **before** dense and BM25 search, so they never reach the LLM.

## 6. Failure analysis (config C)

| ID | Type | What happened | Cause |
|---|---|---|---|
| Q01 | Direct | Rejected: `unsupported_numbers` | The grounding check is too strict. The model most likely added a number written differently from the source (for example "3 programs" where the text says "three"), so a correct answer was rejected. |
| Q34 | Multi-chunk | Rejected: `unsupported_numbers` | Same as Q01: a number was formatted differently from the source text. |
| Q38 | Multi-chunk | Rejected: `unsupported_numbers` | Same cause. Dates are a likely trigger: "September 8, 2026" gives the number "8", but the source has "2026-09-08", which gives "08". |
| Q20 | Direct | Answered 130 instead of 133 credit hours | Generation error. The 3B model ignored the exception in brackets ("BS SE and CS require 133"). The citation was valid, but the fact was wrong. |
| Q26 | Paraphrased | Abstained wrongly | Reasoning step needed. The answer requires knowing that 92% falls in the "90% or above" band; the small model did not make this inference. |
| Q35 | Multi-chunk | Partly wrong | Retrieval miss: the CSV row for outside-city transport (30,000) was not in the top 3. The model also cited the tuition refund policy for the transport refund (wrong source, valid label). |
| Q49 | Unanswerable | Said "pets are not allowed" | Hallucination. The hostel rules do not mention pets. The model generalised from "cooking appliances are not allowed". The number check cannot catch this because the answer contains no numbers. |

**Two lessons from these failures**

- **Citation validity is not factual grounding.** Q20, Q35 and Q49 all had valid citation labels, but the content was wrong or unsupported.
- **Keyword matching is not proof of correctness.** Q30 was scored as correct because it contains "internship", but its first sentence ("No, you do not need to work at a company") is misleading.

## 7. Proposed improvements

1. **Normalise numbers in the grounding check:** remove leading zeros, convert number words ("three") to digits, and parse dates. This would recover Q01, Q34 and Q38 (+7% answer accuracy).
2. **Use a larger LLM** (for example `llama3.1:8b` or an Azure/OpenAI model) to reduce misreading (Q20), missed inferences (Q26) and hallucination (Q49). This needs a GPU or an API key.
3. **Add a semantic reranker** (cross-encoder) after hybrid retrieval and use top-k = 5 for multi-part questions (Q35).
4. **Store CSV files one row per chunk, with a header sentence** ("Transport, outside city routes, 30,000 PKR per semester"), so table rows embed and retrieve better.
5. **Add a sentence-level faithfulness check:** an NLI model or LLM judge checks every claim against its cited chunk. This would catch Q49-type hallucinations that contain no numbers.
6. **Grade answers with an LLM or human judge** in addition to keywords, to avoid false positives like Q30.

## 8. Limitations

- Ollama runs on the CPU: about 20 s per answer. This is fine for a demo but too slow for production use.
- The 3B model sometimes ignores the citation rules or adds outside knowledge; the validation layer catches many but not all of these cases.
- The prompt-injection filter is pattern-based and could miss new attack wording. The system prompt and context labelling are the second line of defence.
- The dataset is small and synthetic, so the scores may not carry over to real university documents.
- The API keys are static demo keys; a real deployment needs proper authentication (for example OAuth or JWT).