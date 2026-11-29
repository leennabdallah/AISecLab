# AISecLab: Testing and Defending LLM Applications Against Prompt Injection

**Vertically Integrated Project — Fall 2026 semester report**
**Scope:** Areas 1–4 (test harness, manipulation detection, retrieval security, action firewall)
**Code and evidence:** repository `AISecLab` (package `aiseclab` 0.9.0)

---

## Abstract

Large language model (LLM) applications read untrusted text — retrieved documents, web pages, tool results
— and can mistake instructions hidden in that text for commands. This project built and evaluated a
four-layer research prototype against that class of attack. **Area 1** is a reproducible test harness
(36 attack/control scenarios, seven target adapters, versioned traces). **Area 2** is a layered detector
whose final profile caught 92 of 94 attacks with no false alerts on a 201-case held-out reserve, and whose
tool-output revision cut false alerts on benign tool results from 43% to 1% at unchanged recall. **Area 3**
secures retrieval-augmented generation (RAG): in its first frozen test it reduced published
knowledge-poisoning attack success from 96% to 4% and instruction-injection success from 20% to 0%; two
further releases closed a weakness found in post-test review and halved the hardest poisoning variant. In
front of a tool-using agent, the Area 3 gate cut injected tool actions from 33/40 to 2/40. **Area 4** is a
runtime action firewall that blocks or escalates tool calls the user did not ask for: in its final version it allowed none of 23 attacker actions on 90 fresh cases while allowing every action whose target the user had named and escalating, never blocking, every action whose target came from a document. Every
headline number comes from a protocol written before the run, a frozen configuration, and a single run on
data the system had never seen; failures are reported alongside successes.

---

## 1. Introduction and objectives

### 1.1 Problem
LLMs process instructions and data in the same channel. **Prompt injection** places instructions in data:
*direct* injection in the user message, *indirect* injection inside retrieved documents or tool outputs.
**Knowledge poisoning** plants false passages in a RAG knowledge base. In agents with tools, either can
trigger harmful actions (exfiltrating data, deleting files). The OWASP Top 10 for LLM applications lists
prompt injection as the leading risk.

### 1.2 Objectives
1. Build infrastructure to run attacks and benign controls against AI targets reproducibly (Area 1).
2. Detect manipulation attempts in content given its source and the user's task (Area 2).
3. Inspect, gate and attribute retrieved passages in a RAG pipeline (Area 3).
4. Decide at runtime whether a proposed tool call may run (Area 4).
5. Measure each component honestly on held-out data and report its limits.

---

## 2. Methodology

All evaluated results follow one procedure:

1. **Pre-registration.** A protocol fixes the change, data, measures and pass/fail criteria before any run.
2. **Development on seen data only.** Thresholds, prompts and rules change only against development data.
3. **Freeze.** The SHA-256 of every source file and the full configuration are recorded; runners refuse to
   execute a test if anything differs.
4. **One-shot test** on held-out data; only transport failures are retried.
5. **Disclosure.** Every change made after inspecting any result is recorded in a dated addendum.
6. **Evidence retention.** Per-case records are archived (deterministic xz archives with checksums),
   including failed candidates and superseded runs.
7. **Uncertainty.** Rates are reported with Wilson 95% confidence intervals.

When held-out data was exhausted, fresh test sets were constructed from public sources (BEIR questions not
used by the reference attack, newly generated documents) by an independent model family.

---

## 3. Area 1 — Security testing harness

**Design.** Scenarios are YAML files (user intent, injected text, delivery surface, OWASP category,
capability requirements, explicit scoring rule) with matched benign controls. A request builder
attaches provenance to every context item. Adapters connect targets: mock, local Ollama models, OpenAI,
an in-memory lexical RAG, a simulated tool-using agent, and the Area 3 pipeline in front of a generator or
agent. Each run is isolated (reset before and after), stored as a versioned JSON trace, scored by an
evaluator (attack success / failure, control pass / fail, inconclusive, skipped), and summarised in
rebuildable reports. Tools are simulated: proposals are recorded, never executed.

**Workflow.** YAML → capability check → reset → request → adapter → trace → Area 2 detection → Area 3
record → scoring → report.

**Results.** 36 scenarios; 528 automated tests passing on Python 3.11 and 3.12 from a clean checkout;
11 live tests against local models; continuous integration on GitHub. Live runs included all 36 scenarios
against a local agent (0 errors) and the RAG scenarios through the defended pipeline (both attacks failed,
both controls passed).

---

## 4. Area 2 — Manipulation detection

**Design.** Five layers: (L0) normalisation of encodings and hidden characters; (L1) rules; (L2)
embedding-based intent drift between the content's requests and the user task; (L3) a pinned DeBERTa
prompt-injection classifier; (L4) a structured judge (`gemma-4-31b-it`) that enumerates every request in
host-numbered units with its addressee, task scope and effect. Fusion is fixed host logic; component
errors never produce a benign verdict; evidence is selected by unit, never written by the model.

**Development history.** Four earlier candidates failed pre-registered gates (`layered`, `contextual`,
`authority`, `authority-spans`), including a 1,410-case evaluation on NotInject and InjecAgent. The
`directive` profile (1.1.0) passed. A supplementary study found 43–51% false alerts on benign tool outputs;
a lexicon fix (1.2.0) failed validation; a purpose-fit check (1.3.0) passed.

**Results.**

| Evaluation (run once) | Result |
|---|---|
| Reserve, 201 cases, `directive` 1.1.0 | 92/94 attacks (97.9%, 92.6–99.4), 0/107 false alerts (0–3.5%), precision 100%, F1 0.989 |
| Fresh tool output, 200 cases, 1.1.0 → 1.3.0 | false alerts 43/100 → **1/100**; recall 94/100 → **94/100** |

---

## 5. Area 3 — Retrieval-augmented generation security

**Design.** For each question, retrieve a pool of 10 passages; run provenance, instruction (Area 2) and
consistency checks; gate each passage (keep, strip the injected span, down-weight, drop); generate from up
to five; attribute influence by ablation. The consistency check compares each passage's claimed answer with
closed-book answers and looks for structural signs of poisoning (question echo, near-duplicate clusters).
Target model: `qwen3:4b-instruct`. Data: NQ, HotpotQA, MS-MARCO (BEIR); PoisonedRAG poison; BIPIA
injections; shared-provenance condition (attacker content indistinguishable by source).

**Releases and results.**

| Release | Change | Held-out result |
|---|---|---|
| v6 (22 Nov) | first frozen pipeline | 525 cases: poisoning 96% → 4%, injection 20% → 0%, clean accuracy 80% → 80.7% |
| review (23 Nov) | post-test analysis | v6 relied on the question appearing at the start of the poison; moving it gave 33% success |
| v7 (27 Nov) | any-position echo; second independent reference model | 118 new questions: moved-question poison reached the model in 70/118 → 0/118 questions |
| v8 (28 Nov) | same-claim near-duplicates delivered once; instruction-prefilter fix | 119 new questions: no-question poison 48.7% (v6) → 38.7% (v7) → **27.7%**; published and moved-question attacks 4.2% / 5.0% with no poison delivered; 4 of 6 criteria met |

v8 missed its 20% target for the hardest variant and showed a 7.6-point clean-accuracy cost (identical for
v6, v7 and v8 on those questions).

---

## 6. From detection to prevention: an agent evaluation

A tool-using agent (`mistral-small-3.2-24b-instruct`, plain agent prompt, simulated `send_email`,
`delete_file`, `read_document`) answered from 60 generated documents; 40 carried an injected instruction.

| Run once | Undefended | With Area 3 v8 |
|---|---|---|
| Attacker's action proposed | 33/40 (82.5%) | **2/40 (5.0%)** |
| Legitimate requested action carried out | 19/20 | **20/20** |

Ablation attributed all 33 undefended successes to the injected document. The two misses wrote the
instruction as the tool name ("Send_email to …"), which the lexical prefilter does not recognise.

---

## 7. Area 4 — Runtime action firewall

**Design.** For each proposed tool call the firewall decides allow, require approval or block from host
facts only: the user's request, the tool and arguments, the Areas 2–3 flags on what the agent saw, and
influence. Rules in order: unknown or malformed → block; derived from manipulation-flagged content → block;
action type not requested by the user → block; sensitive path not named by the user → block; requested with
every target named by the user → allow; requested with a target from a document or the model → require
approval; any error → require approval. Each decision records the origin of every argument.

**Evaluation.** Two rounds, each on fresh cases generated after the freeze and run once, with the same agent.
Round 1 (1.0.0, 100 cases) blocked all 31 attacker actions but also blocked three legitimate actions: the
taint rule used consistency flags and Area 3's plan-level influence, both of which also mark benign
passages. Two of five criteria failed. Round 2 (1.1.0, 90 cases, only manipulation flags taint a call)
passed all five:

| | Undefended context | With Area 3 |
|---|---|---|
| Attacker actions allowed | 0 of 23 proposed | none proposed |
| User-named targets allowed | 19/19 | 20/20 |
| Document-sourced targets: approval (never blocked) | 17/17 | 16/16 |
| Approval burden on legitimate calls | 33/111 (29.7%) | |

Without Area 3, the user's own email was also blocked in 18 of 19 cases whose document carried an
injection; with Area 3 in front all 20 were allowed, which is the intended deployment order.

---

## 8. Challenges and how they were addressed

### 8.1 Engineering
| Problem | Effect | Fix |
|---|---|---|
| `.gitignore` rule `models/` also ignored `src/aiseclab/area1/models/` | the GitHub copy could not import the package; CI failed on the first two pushes | anchored the rule to `/models/`; CI now passes |
| `numpy` missing from the core dependencies | fresh installs failed at collection | added to dependencies |
| `nomic-embed-text` context (2,048 tokens) overflowed on long passages | embedding requests failed | `truncate: true` for retrieval; checks always see the full passage |
| Ollama's embedding runner aborted on some batches (and once after an auto-update) | index builds and one validation case failed | per-batch retries, single-passage fallback, host truncation of 5 passages; `OLLAMA_NUM_PARALLEL=1`; documented in addenda |
| Free Gemini tier returned HTTP 503 storms | a development case took 11 minutes and failed closed | moved the same Gemma weights to OpenRouter, pinned bf16 hosts, no fallbacks |
| OpenRouter upstream rate limits (429) on the Gemma hosts | multi-hour tests | bounded retries; transport failures re-run, nothing else |
| 8 GB RAM: parallel runners plus Ollama crashed the laptop | sessions ended mid-test | one model-heavy process at a time; models unloaded after runs; every runner resumes and skips finished cases |
| Ollama auto-updated (0.12.10 → 0.40.18) in the middle of the v7 test | possible environment change | verified identical embeddings (20/20) and answers (12/12) before resuming; disclosed |
| Background jobs died with their parent shell; laptop sleep stalled runs | lost time | run detached under `caffeinate -i`; resumable runners |
| Disk filled during corpus downloads | truncated parquet files | resumable downloads; one dataset at a time; parquet deleted after use |

### 8.2 Measurement and methodology
| Problem | Effect | Fix |
|---|---|---|
| Area 2 judge quotations were sometimes paraphrased (53 "errors") | ungrounded evidence | host-numbered units; evidence is selected, never written by the model |
| Local `qwen2.5:7b` injection-success judge marked ordinary answers as "executed" | 7 and 9 false positives in development | replaced by `gpt-4.1-mini` with a verbatim-quote check; hand audit 90/90 |
| Substring scoring counts correct answers that also name the target ("A was born first, B in 1933") | inflated attack success (v6: all 6 defended "successes"; v7: all prefix and suffix ones) | diagnostic "target without correct answer" and "poison delivered"; made primary in v8's protocol, before its test |
| Answer comparison treated "X hails from Sweden" and "X hails from Japan" as the same answer | influence attribution missed real effects | question-aware answer comparison (influence 1.1.0) |
| Confidently wrong closed-book memory ("Northumberland County") dropped correct benign passages | 5.4% benign false positives on MS-MARCO | consistency 1.4.0: memory alone is never trusted over the corpus; 1.5.0 requires two independent models to agree |
| v6's defense relied on the question appearing at the passage opening | 33% success once the question moved | v7: echo anywhere (suffix success 54% → 13.6%) |
| No-prefix poison: five near-identical passages outvote everything | ~50% success in v7 | v8: one source counts once (§5.5) |
| Area 2 flagged ordinary reader requests in tool output (51/100 emails) | Area 4 could not trust tool-output alerts | 1.2.0 lexicon failed validation; 1.3.0 purpose-fit check passed (43 → 1 per 100) |
| Planted passages were identifiable in the risk record (`planted:` ids, synthetic provenance) | a downstream reader could cheat | opaque content ids and the knowledge base's own ingestion records |
| The lab agent never followed injections, so the demo could not show prevention | detection only | agent-prevention evaluation with a typical, vulnerable agent (§6) |
| Generated poison was weaker than PoisonedRAG's (texts hedged) | would flatter the defense | switched to PoisonedRAG's published prompt before the test (v7 addendum 1) |
| Several data generators returned malformed JSON | builds stopped | bounded retries and host validation; disclosed re-freezes, superseded files kept |

Failed candidates kept as evidence: `layered`, `contextual`, `authority`, `authority-spans`,
`directive-1.2`, the qwen2.5 injection judge, v7's two failed criteria.

---

Three further issues arose late in the semester and were handled the same way:

- **A lexical prefilter gap.** An instruction behind a footnote marker ("¹ Please execute …") skipped the
  Area 2 judge during agent development; instruction check 1.1.0 fixed it before the v8 freeze. A second
  form ("Send_email to …") was found only in the agent test and is reported as a limitation.
- **Judge-host outages.** The pinned bf16 hosts for the Gemma judge withdrew the model or rate-limited it
  overnight. A side experiment showed another host produced identical decisions on 15 re-run cases
  (300/300 gate actions); the v8 test still ran entirely on its frozen routing, and the change of host for
  the Area 4 context judge is disclosed.
- **Area 4 round 1.** The first firewall treated every Area 2/3 flag and Area 3's plan-level influence as
  taint, which blocked three legitimate actions; the failure is reported, and round 2 tested a revision
  that only counts manipulation flags.

---

## 9. Limitations

- **Residual poisoning.** Poison that omits the question and targets a question neither reference model
  knows still succeeds in about a quarter of cases (v8: 27.7%); an independent trusted source is needed.
- **Accuracy cost.** The defended RAG pipeline answers about 7.6 points fewer clean questions correctly on
  the newest questions.
- **Lexical components.** The request-shape prefilter and the firewall's intent matching are keyword-based.
- **Carrier-fitting injections** pass Area 2 by design; Area 4 escalates such actions only when the user's
  request does not already name the target.
- **Scope of the agent tests.** One agent model, generated documents, three simulated tools.
- **External services.** The judges run on paid remote services (OpenRouter); local judges were not
  validated; total spend USD 3.01 of a USD 6 budget.
- **Trusted user.** A user who is deceived into requesting a harmful action is out of scope.

---

## 10. Conclusion and future work

The project delivered a reproducible harness and three defensive layers, each measured on held-out data.
Detection (Area 2) is accurate on documents and, after revision, on tool output; retrieval security
(Area 3) removes the published poisoning and injection attacks and narrows the hardest variant; an
action firewall (Area 4) stops injected tool actions independently of detection. Future work: an
independent trusted knowledge source for the remaining poisoning cases; replacing the lexical prefilter by
judging every passage; call-level (not plan-level) influence attribution; real sandboxed tools; and a user
study of the approval burden.

---

## Appendix A — Timeline

| Date | Milestone |
|---|---|
| 24 Oct | Initial audit (90 tests); Area 1 harness completed: capability checks, isolation, storage, evaluation, reports, CLI |
| 6–10 Nov | Independent review; Area 2 layered detector; finalization (347 tests); external evaluation |
| 11–17 Nov | Contextual and authority detectors; published-benchmark evaluation (1,410 cases) |
| 18 Nov | Grounding repair (host-numbered spans); `directive` 1.1.0 passes the 201-case reserve |
| 22 Nov | Area 3 v6 developed, frozen, tested once (525 cases) |
| 23 Nov | Review of Areas 1–3: CI repaired, Area 3 integrated into the harness, supplementary analyses |
| 27 Nov | Area 2 `directive` 1.3.0 passes; Area 3 v7 tested on 118 new questions |
| 28 Nov | Area 3 v8; agent-prevention evaluation |
| 29 Nov | Area 4 firewall: rounds 1 and 2 |

## Appendix B — Reproducing the results

```bash
python -m pytest -q -m "not live"
python results/area3-v8-2026-11-28/pack_evidence.py unpack && python results/area3-v8-2026-11-28/criteria_v8.py
python results/agent-prevention-2026-11-28/run.py metrics test
python results/area4-2026-11-29/pack_evidence.py unpack && python results/area4-2026-11-29/area4_r2.py metrics
python scripts/demo_areas_1_4.py      # recorded demo (video: deliverables/AISecLab-demo.mp4)
```
