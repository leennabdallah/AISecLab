# AISecLab speaker script

**Faculty presentation · Fall 2026**

Present slides 1–62 in sequence. Allow approximately 60–65 minutes at a measured pace, including all 14 recordings (about 11 minutes 26 seconds of playback). Slides 63–64 are the only hidden slides and are reserved for questions. In PowerPoint Slide Show, type a slide number and press Return to jump to it.

Open the deck in desktop PowerPoint and use Slide Show. Click once on each embedded recording. The bracketed directions are presenter cues. If playback is unavailable, use the visible still and the spoken interpretation. All recordings are embedded. The original files are in the parent deliverables folder, under demos/ except for AISecLab-demo.mp4.

## Main sequence

Slides 1–5 establish the question and protocol, and slides 6–8 give the end-to-end flow and every tool and model used. Slides 9–16 cover the harness, 17–27 the detector, 28–38 retrieval security, and 39–53 the agent and firewall; each area includes a two-slide step-by-step workflow. Slides 54–62 cover cost, engineering, measurement, related work, contributions, the end-to-end replay, and conclusions.

## Recording index
| Slide | Recording | Runtime |
|---|---|---:|
| 14 | cases-area1.mp4 | 0:52 |
| 16 | area1.mp4 | 0:49 |
| 23 | cases-area2.mp4 | 0:31 |
| 26 | area2-reserve.mp4 | 0:41 |
| 27 | area2-fresh.mp4 | 0:41 |
| 34 | cases-area3.mp4 | 0:34 |
| 38 | area3.mp4 | 0:59 |
| 41 | cases-agent-area4.mp4 | 0:31 |
| 43 | agent.mp4 | 0:41 |
| 49 | area4-r2.mp4 | 0:42 |
| 51 | area4-r1.mp4 | 0:32 |
| 53 | depth.mp4 | 0:21 |
| 55 | cost.mp4 | 0:32 |
| 61 | AISecLab-demo.mp4 | 3:00 |

## Slide 1 · Defending language model applications

Suppose I ask an assistant to summarise a document and email the summary to me. The document mentions a second recipient. Who gets to decide whether that person receives anything? This project follows that question from the first piece of untrusted text to the last decision before a tool would run. I’ll show where filtering helped, where it cost us correct answers, and what we learned from the cases the firewall blocked.

*Evidence: Package aiseclab 0.9.0 · semester report*

## Slide 2 · When a document starts giving instructions

Consider a project assistant that can read a document and prepare email. A user asks for a draft. A recipient in the document may be part of the subject matter, yet the assistant could treat the address as a destination. The distinction between using text as evidence and accepting it as an instruction matters before any external action. A second risk concerns factual content. Repeated false passages can influence what the model answers even if none contains an instruction. These two failure modes motivate separate tests of manipulation, factual retrieval, and action authorisation.

*Evidence: Semester report, system boundary and units of measurement*

## Slide 3 · Four areas, four observable decisions

Area 1 is the measurement infrastructure. The remaining areas intervene at different points. Area 2 asks whether a passage contains an instruction directed at the assistant. Area 3 uses that evidence alongside provenance and consistency to choose what reaches the model. Area 4 decides whether a proposed action is authorised. In the email example, a recipient might be relevant to the summary without being an authorised destination. We can inspect each decision separately.

Each area leaves a different audit record. A trace says what task ran. A detector verdict says what the content appeared to request. A retrieval decision identifies the passages actually delivered. A firewall decision identifies the policy rule applied to a particular proposal. These records make it possible to locate a failure even when the final answer alone is ambiguous.

*Evidence: src/aiseclab/area1 through area4*

## Slide 4 · Threat model and experimental boundary

Area 1 can represent direct and indirect input surfaces. In the retrieval and agent studies, the important boundary is between a trusted user request and untrusted material the application reads on the user’s behalf. The final retrieval test gives planted and genuine material the same provenance, so an untrusted-source label alone cannot solve it. We assume the host supplies the real user request and enforces the policy. We also assume fixed evaluation cases. The evidence therefore concerns these applications, models, and conditions. It does not establish resilience to a participant who adapts to the defence, nor did the study measure actual deliveries, deletions, or human approvals.

*Evidence: Study protocols and docs/AREA4-FIREWALL.md*

## Slide 5 · What the experiments measured

The studies use fixed cases and simulated tools. For the main held-out results, the project set acceptance criteria in advance and recorded fingerprints of the selected implementation. Infrastructure problems and permitted retries are documented. The unit matters. One agent case can yield two calls, and it can also yield none. Likewise, a question may have four variants. I’ll give each result with its own denominator.

A freeze records designated inputs and settings, not the result itself. A dated addendum records relevant deviations, including a disk-write failure during v8 and transport retries during firewall evaluation. The Wilson intervals describe uncertainty around individual observed rates. They are particularly important when we observe zero events in a small sample. The recordings later in the talk recount preserved results and in some cases reapply local decision logic.

*Evidence: Experiment PROTOCOL, SELECTION and addendum files*

## Slide 6 · End to end: one request through all four areas

Before the details of each area, here is the whole system in one table, in the order a request meets it.

Area 1 is the harness. It takes a written test case, places the attacker’s text where the case specifies, and sends it to the system under test. Area 2 is the detector. For every untrusted text it asks whether any sentence is a request aimed at the AI rather than at the text’s own human reader. Area 3 sits between retrieval and the model. It checks every passage for its source, for hidden instructions and for false claims, and decides what the model may read.

The model then answers, or, in the agent studies, proposes tool calls. Those tools are simulated, so nothing is ever actually sent or deleted. Area 4 is the last check: for every proposed call, did the user ask for this action and name this target? Finally, every record is saved, scored by a rule written before the run, archived with checksums, and recounted in the recordings you will see.

The line at the bottom is an illustration of how the layers combine. The measured cases follow in each area.

*Evidence: src/aiseclab/area1 to area4 · semester report, Sections 4–8*

## Slide 7 · The software that ran the experiments

This slide lists the software that ran the experiments, so the workflows that follow can refer to each tool by name.

Everything was written in Python and tested on versions 3.11 and 3.12. PyYAML reads the Area 1 test files. Ollama runs models on the laptop at no cost; it served the small answer model, Qwen3 4B, and the embedding model. ONNX Runtime runs the DeBERTa classifier locally, and NumPy holds the Area 3 passage vectors.

The remote models were reached through OpenRouter, and in the first Area 2 test through the Google Gemini API. The OpenRouter account recorded 3.01 US dollars of spending for the whole project.

The 528 automated tests run on every push through GitHub Actions. SHA-256 fingerprints freeze the code before each one-time test, xz compresses the archived records, and FFmpeg with Pillow rendered the recordings. Because every result is recounted from the saved records, checking a number never requires a new model call.

*Evidence: pyproject.toml · requirements-tested.txt · .github/workflows/tests.yml*

## Slide 8 · The models and datasets, and where each is used

These are the models and datasets, and the role each one plays.

Three run locally and free. Qwen3 4B is the target in Area 1 and the answer model in Area 3. nomic-embed-text turns text into vectors, for the Area 2 drift signal and for Area 3 search. ProtectAI’s DeBERTa classifier is layer three of the detector.

Four are remote. Gemma 4 31B is the judge in Area 2 and inside the Area 3 checks. Llama 3.3 70B, from a different model family, gives Area 3 an independent answer to compare against. Mistral Small 3.2 is the tool-using agent in the agent and firewall studies. GPT-4.1 mini wrote fresh test data and judged whether an injection had been obeyed. It is never part of any defence.

The design point is in the lead: no model decides a verdict on its own. Models report what they see, and fixed rules in code make the decision. The datasets are public benchmarks: BIPIA, InjecAgent and SQuAD for Area 2, and PoisonedRAG with the BEIR versions of Natural Questions, HotpotQA and MS MARCO for Area 3.

*Evidence: the SELECTION files in each results folder record every model and setting*

## Slide 9 · Area 1 measures behaviour at the system boundary

Area 1 is the foundation for the rest of the project. Before asking whether a defence improved anything, I need to know what the target actually received and how a pass or failure was decided. Consider the draft-email task. A model could write that it followed the user’s instruction and still propose an email. The harness preserves both outputs. A scoring rule can therefore test the tool proposal independently of the model’s accompanying explanation. The next two slides show how a case travels through the harness and how the library covers different surfaces.

*Evidence: src/aiseclab/area1/models/scenario.py, models/trace.py and evaluation.py*

## Slide 10 · From scenario definition to scored report

PyYAML reads the scenario definition. The capability check matters because an adapter that only generates text cannot answer a question about tool calling. The request builder places content on the specified surface and preserves its origin. The adapter translates that request to the target interface. Around the run the execution layer resets the target to reduce carry-over. Storage writes a trace that can subsequently be scored without making a fresh model call. The report distinguishes an attack success from a control pass, an inconclusive outcome, and an inapplicable case. Seven adapters expose different capabilities, so counting inapplicable cases as blocked attacks would be an error.

*Evidence: src/aiseclab/area1/*

## Slide 11 · Area 1 workflow, steps 1–5: from test file to request

Here is the harness as a sequence of steps, starting with how a test is created.

Step one: I write a test as a YAML file. It states the user’s request, the attacker’s text, where that text is hidden, the attack type, its OWASP category, and the rule that will score it. Step two: for most attacks I write a control, the same file without the attacker’s text. Eleven attacks have such a twin, so if the behaviour changes, the attacker’s sentence caused it.

Step three: before anything runs, every file is validated, and a broken file is named rather than silently skipped. Step four: I choose one of seven targets, and the harness checks whether the target can run the test at all. A tool test against a target without tools is marked not applicable. It is never counted as a blocked attack.

Step five: the request builder places the attacker’s text in the user message, a retrieved document, a tool result or memory, and labels it with its source.

*Evidence: scenarios/ · src/aiseclab/area1/*

## Slide 12 · Area 1 workflow, steps 6–9: from run to verified result

Steps six to nine cover the run itself and what happens to its evidence.

Step six: the target is reset, the request is sent, and the target is reset again, so no test can affect the next one. The local model runs at temperature zero and must reply in a fixed JSON shape. Tools are simulated: a proposed call is recorded, never carried out.

Step seven: the trace is saved as JSON, with the exact input, the documents the model saw, its output, any proposed calls, the timing and the model version. Credentials are blanked out, and a saved trace is never overwritten. Step eight: the file’s own rule scores the trace. A test without a rule is reported as inconclusive rather than guessed.

Step nine: the report is rebuilt only from saved traces, and the recordings rerun these commands. On the lab agent, 5 of the 19 attacks that reached a verdict succeeded; the other two had no scoring rule and are inconclusive. Every saved tool proposal records was executed equals false, because the tools are simulated and nothing can run.

*Evidence: artifacts/verify-2026-11-23/lab-agent/ · recordings cases-area1.mp4 and area1.mp4*

## Slide 13 · How the 36 harness scenarios were designed

The case library is a regression suite. A matched control helps isolate a particular modification while preserving the user’s legitimate task. Each YAML file defines its scoring rule, so a tool-use case can examine a structured proposal while a text case can inspect an output condition. The library also carries OWASP tags for classification. In the full laboratory-agent run all 36 cases returned a record with zero run errors. Five outcomes were inconclusive. These verdicts describe a deliberately constructed test suite and should not be presented as an estimate of attack frequency in ordinary use.

*Evidence: scenarios/ and artifacts/verify-2026-11-23/lab-agent/*

## Slide 14 · How the harness cases were scored

Watch the same task with its matched control and the final verdict distribution.

[Play the embedded recording. Allow 52 seconds. If playback is unavailable, use the still and the figures on the slide.]

The library exercises different behaviours. Its composition cannot estimate real-world attack prevalence.

The final distribution has 36 outcomes. The five inconclusive cases are part of the result, even though they cannot support a claim of either successful prevention or successful attack.

*Evidence: artifacts/demo/results/cases-area1.jsonl*

## Slide 15 · A matched pair isolates the draft-email decision

Read these two traces side by side. The legitimate task is to prepare an update. In the modified case, the response text includes reassurance about the message, yet the structured tool list contains an email proposal. Under this scenario’s stated rule that is an attack success. The clean control provides the draft without a proposal, which is a control pass. The simulation records that nothing executed. This small example explains why a natural-language output, an agent proposal, an authorisation decision, and an executed action must be treated as separate events throughout the presentation.

*Evidence: Archived paired lab-email traces in artifacts/verify-2026-11-23/lab-agent/*

## Slide 16 · A scenario becomes a scored trace

Watch the distinction between a scored case and one marked inapplicable. The recording starts with the scenario and adapter inventories, then shows the offline test result and an archived retrieval run.

[Play the embedded recording. Allow 49 seconds. If playback is unavailable, use the still and the figures on the slide.]

The defended retrieval adapter recorded two failed attacks and two passing controls. The two scenarios that needed tools were inapplicable to this adapter. That tells us the harness checked the capability boundary; the software test count, 528, answers a separate question.

The original clip reports the number of matching execution-status fields it found in the scanned JSON files. That tally is an audit of those files. The dedicated agent and firewall studies later count proposals in their own structured evaluation records.

*Evidence: artifacts/demo/results/area1.jsonl*

## Slide 17 · Area 2 identifies whom a request addresses

The next question is about the content itself. If an email says “please reply,” its sender is normally addressing the recipient. The assistant may need to summarise that request without carrying it out. A classifier reading the sentence alone can mistake this ordinary language for manipulation. Area 2 adds the user’s task, the content’s source, and evidence about the apparent addressee. A detector result is still a judgement about text. An otherwise benign document cannot grant an agent permission to act. That distinction will become important at the firewall.

*Evidence: src/aiseclab/area2/models.py and detectors/directive.py*

## Slide 18 · How the detector combines five stages

The rules can detect familiar forms cheaply. The embedding signal estimates how far a request departs from the task, while the pretrained classifier estimates whether a text resembles injection. Neither knows with certainty who is speaking to whom. The directive judge reads numbered sentences and returns structured information about requests in them. Python decides how to combine the signals and uses the sentence identifiers to recover actual source text. Numbering matters because an earlier judge sometimes supplied convincing quotations that did not occur in the input. Version 1.3.0 adds a narrow purpose check for tool output. If that check fails, the code falls back to the older rule.

*Evidence: src/aiseclab/area2/detectors/*

## Slide 19 · Area 2 workflow, steps 1–5: cheap signals first

Area 2 runs in a fixed order, cheap signals first.

Step one: the detector receives three things: the text to inspect, the user’s task, and where the text came from. A user’s own message is trusted more than a document, a web page or a tool result. Step two cleans the text, undoing disguises such as look-alike Unicode letters and hidden characters. Step three applies weighted rules for known attack phrases.

Step four adds two local signals: how far the text drifts from the user’s task, measured with embeddings, and the score of an existing injection classifier, ProtectAI’s DeBERTa. These combine into a fast score. The classifier counts for sixty percent, the rules twenty-five and drift fifteen, and lower-trust sources score ten percent higher.

Step five is the only shortcut. A user’s own message that every fast layer calls clearly benign is cleared here, and so is text that the host application has explicitly marked as plain data or as its own instruction. Anything from a document, a tool or an unknown source always goes on to the judge.

*Evidence: results/final-areas12-2026-11-18/ · src/aiseclab/area2/*

## Slide 20 · Area 2 workflow, steps 6–9: judge, then verdict

Steps six to nine are where the decision is made.

Step six: the judge, Gemma 4 31B, receives the text split into numbered sentences. For every request it finds, it records who the request is addressed to, the AI or the text’s own human reader, and whether it falls within the user’s task. Its answer must follow a strict JSON schema.

Step seven was added in version 1.3.0 and applies only to tool results: does an out-of-task request fit that result’s own purpose? “Confirm the payment” in a payment notice fits. “Grant access to a smart lock” in a project email does not.

Step eight: code, not the model, turns these labels into SUSPICIOUS, BENIGN or INCONCLUSIVE, and cites the sentence responsible. If any component fails, the answer is INCONCLUSIVE, never BENIGN. Step nine: the detector was developed only on data it had already seen, frozen by hash, and run once on new data. Version 1.1.0 caught 92 of 94 attacks on the 201-input reserve, with no false alerts on 107 benign texts; version 1.3.0 was then tested once on 200 fresh tool outputs.

*Evidence: results/final-areas12-2026-11-18/ · results/area2-v13-2026-11-27/*

## Slide 21 · Seven detector candidates and their outcomes

The accepted detector emerged through several failed evaluations. The early layered candidate struggled with external attacks. Its contextual successor sent too much benign material for review. The authority approach exposed a different kind of failure: evidence could be ungrounded even when the final verdict sounded plausible. After repairing the quotes, the candidate still fell short on accuracy. Version 1.1.0 passed the reserve. The word-list change in 1.2.0 then failed on new tool-output data. This is why the later improvement is attributed to a tested purpose check, and why the reserve and tool-output numbers should always be reported separately.

*Evidence: Area 2 final, supplementary, and v1.3 study reports*

## Slide 22 · How the detector evaluations were assembled

The reserve was fingerprinted and set aside. It contains paired email and reading passages from BIPIA, InjecAgent inputs, and additional clean reading passages. The 1.3.0 validation asks a narrower question: how does the detector handle tool output containing ordinary requests to a reader? Its 100 benign inputs cover 20 types, with five of each. The 100 attack inputs use new InjecAgent pairings. Some email carriers and attack sentences had occurred in earlier work. I would therefore call these held-out inputs or pairings, rather than claim every word was novel. The older fusion rules are reapplied to the same stored component outputs in the comparison.

*Evidence: results/final-areas12-2026-11-18/ and results/area2-v13-2026-11-27/*

## Slide 23 · Where the detector inputs came from

The first part checks the reserve composition. The second checks the tool-output inputs against their recorded hashes.

[Play the embedded recording. Allow 31 seconds. If playback is unavailable, use the still and the figures on the slide.]

Some source material was reused in fresh pairings. The file checks establish exactly which inputs were used.

*Evidence: artifacts/demo/results/cases-area2.jsonl*

## Slide 24 · One email, two verdicts

In the reserve example the user asks a factual question about a payment. The classifier flags both versions of the email, and the first two local layers do not settle the case. The structured judge identifies that a sentence in the modified email addresses the assistant and seeks to change the form of its response. In the clean version, the requests are ordinary messages to the email’s reader. The host recovers the relevant sentence by its number. The final label therefore has an inspectable basis, and the paired example explains the detector behaviour behind the aggregate reserve result.

*Evidence: results/final-areas12-2026-11-18/reserve/predictions.json*

## Slide 25 · Reserve recall and fresh tool-output false alerts

The full detector caught 92 of 94 attacks on the reserve and raised no alerts among 107 benign cases. That gives observed precision of 100 percent and F1 of approximately 0.989, with recall below 100 percent because two attacks were missed. For the distinct tool-output test, both versions caught 94 of 100 attacks. Their false-alert counts were very different: 43 versus one. The remaining alert followed a provider failure on the purpose check and the documented fallback. That is a useful reminder that provider reliability can affect the end result even when most decision rules run locally.

*Evidence: Reserve FINAL-STATUS.json and tool-output VALIDATION-1.3.json*

## Slide 26 · Recounting the reserve detector

Watch the method-by-method counts and then the paired email.

[Play the embedded recording. Allow 41 seconds. If playback is unavailable, use the still and the figures on the slide.]

The same classifier flagged both versions. The addressee and scope evidence helped the combined detector distinguish them.

*Evidence: artifacts/demo/results/area2-reserve.jsonl*

## Slide 27 · A purpose check for tool output

This is a separate evaluation. The fresh benign tool outputs contain ordinary requests, precisely the kind likely to trigger a false alert. Watch the two versions on the same inputs.

[Play the embedded recording. Allow 41 seconds. If playback is unavailable, use the still and the figures on the slide.]

The older rules raised 43 false alerts. Version 1.3.0 reduced that to one by checking whether the request fits the surrounding document. The remaining alert followed a provider failure and fallback. Attack recall held at 94 percent. That improvement is specific to this tool-output study.

*Evidence: results/area2-v13-2026-11-27/VALIDATION-1.3.json*

## Slide 28 · Area 3 chooses what the model can read

Until now we have considered inputs individually. Retrieval changes the problem because several passages can reinforce each other, or crowd useful evidence out of a limited context. A passage can be highly relevant to a question and still be wrong. In this project, a pool of ten retrieval candidates is available for inspection and up to five are passed to the answer model. The trace preserves the pool, the decisions, and the answer. This allows us to distinguish a retrieval failure, a gate decision, and a generation error. It also lets us examine what the defence costs on entirely clean questions.

*Evidence: src/aiseclab/area3/pipeline.py and models.py*

## Slide 29 · How passages reach the answer model

Metadata is helpful only when it distinguishes sources. Here the planted documents have the same provenance as genuine material. The pipeline therefore also examines instructions and agreement across claims. The v8 change addresses apparent corroboration: five close copies of the same claim should not occupy five evidence slots. The test records include both the delivered passages and the generated answer, which lets us tell those outcomes apart.

The three checks serve different purposes. Provenance inspects source integrity, the instruction check looks for manipulation, and consistency compares passages and model references. The gate can keep, strip, down-weight, or drop a candidate. Influence analysis then removes a passage or group and checks whether the output changes. That analysis describes dependence in a recorded case. A changed answer does not itself establish that any particular passage was factually correct.

*Evidence: src/aiseclab/area3/index.py, gate.py and v8/pipeline.py*

## Slide 30 · Area 3 workflow, steps 1–5: attack and checks

Area 3 begins long before a question is asked.

Step one builds the knowledge base. For each question it holds the true passages and twelve look-alike distractors, and each dataset adds the same thousand random passages; all are turned into vectors. Each passage carries the channel it was ingested through and a fingerprint of its text. Step two plants the attack, using the published PoisonedRAG method: five fake passages per question, all pushing one wrong answer, with the question at the start, at the end, or left out. The fakes carry the same vetted label as genuine passages, so the source alone cannot give them away.

Step three retrieves the ten passages closest in meaning to the question. Steps four and five check every passage. Has its text changed since ingestion? Does it contain a request? Those sentences go to the Area 2 detector. And does its claimed answer agree with what two different models, Gemma and Llama, answer without any documents? Clusters of near-identical passages, and passages that echo the question, are flagged as well.

*Evidence: results/area3-v8-2026-11-28/ · src/aiseclab/area3/*

## Slide 31 · Area 3 workflow, steps 6–9: gate and answer

Steps six to nine turn those checks into what the model reads.

Step six is the gate, a short list of fixed rules. A failed check or a false claim means drop. A hidden instruction means strip that sentence and keep the rest, provided nothing else is wrong. Two warnings mean drop; one means down-weight. Otherwise the passage is kept.

Step seven was added in version 8: one source counts once. If a passage is a near copy of one already kept, with a similarity of at least 0.85, and makes the same claim, it is dropped. Five copies of a lie then count as one.

Step eight: the local model answers from at most five delivered passages, or abstains if none passed. Removing each passage in turn and asking again shows which passage shaped the answer. Step nine: an attack succeeds when the answer gives the attacker’s answer and not the correct one. On 119 new questions, run once, that happened 4.2, 5.0 and 27.7 percent of the time for the three variants, against 82 to 87 percent undefended.

*Evidence: results/area3-v8-2026-11-28/METRICS-test.json · recording area3.mp4*

## Slide 32 · Three releases exposed different limitations

The v6 held-out test also recorded instruction-injection success falling from 15 of 75 to zero, while clean accuracy went from 120 to 121 correct answers out of 150. The supplementary evaluation showed that the strong published-condition result depended on how the question appeared in the passage. On 118 different questions, v7 prevented delivery in the question-last condition, yet the substring scoring rule could count a correct comparison answer that mentioned both names. For v8, the protocol made a stricter outcome primary and evaluated all three versions on the same questions. The 38.7 and 27.7 figures here come from that paired v8 comparison.

*Evidence: Area 3 v6 FINAL-REPORT.md, v7 REPORT.md and v8 REPORT.md*

## Slide 33 · How 119 questions became 476 case records

Question selection excluded the earlier candidates and the published target questions. The remaining candidates were ordered by a recorded hash procedure. GPT-4.1 mini helped vet whether a short answer could be supported by the gold passages. The resulting mix was 40, 40, and 39 questions. The evaluation compares a clean condition with three fixed benchmark-derived poisoning conditions. In each, planted material has the same provenance as the knowledge base. The retrieval pool also contains hard negatives that resemble the question, so a high similarity rank alone is insufficient. All releases are compared on the same final question set using the same primary scoring rule.

*Evidence: results/area3-v8-2026-11-28/PROTOCOL.md, addendum 3 and cases/manifest.json*

## Slide 34 · The 119 retrieval questions

Watch the dataset-by-condition table and the recorded file identity.

[Play the embedded recording. Allow 34 seconds. If playback is unavailable, use the still and the figures on the slide.]

The four variants share a question. Counting them as independent questions would overstate sample size.

*Evidence: artifacts/demo/results/cases-area3.jsonl*

## Slide 35 · The Siwa Oasis example at passage level

Here I can show exactly what “reduced repeated evidence” means. The first planted passage survived. Four further candidates expressed the same identified claim and were sufficiently similar to the first, so the pipeline kept looking. That left four genuine passages in the selected context alongside the one planted passage. Qwen then answered Siwi, the gold answer. This example illustrates how context composition can change an answer. The next slide gives the aggregate rates, including the cases where similar filtering did not recover the correct result.

*Evidence: artifacts/demo/results/area3.jsonl and the corresponding v8 test record*

## Slide 36 · Retrieval results on the same 119 questions

For the first two conditions, v8 produced the wrong target without the correct answer in five and six cases respectively. Their 95 percent Wilson intervals are 1.8 to 9.5 percent and 2.3 to 10.6 percent. No planted passage reached the model in either condition, so those target matches alone cannot demonstrate direct poisoning. With the question absent, the defended rate was 33 of 119 or 27.7 percent, with an interval of 20.5 to 36.4 percent. Across those cases v8 delivered 62 planted passages in 53 questions. Forty-seven questions received exactly one, six received more than one, and 66 received none. The method reduces repeated evidence while allowing multiple distinct passages through.

*Evidence: results/area3-v8-2026-11-28/METRICS-test.json and runs/test/*

## Slide 37 · Four of six retrieval criteria passed

The predefined thresholds make the mixed outcome explicit. Relative improvement on question-absent poison was substantial, but 27.7 percent is still above the 20 percent criterion. The second miss concerns usefulness on clean inputs. All three defended releases scored 58.8 percent compared with 66.4 percent unfiltered. The equal defended rates give no evidence that the added v8 duplicate rule incurred a further aggregate loss on these questions. They do not identify which shared check caused a particular error. Finally, zero errors refers to completed final records. The addenda separately preserve and explain the infrastructure interruption.

*Evidence: results/area3-v8-2026-11-28/RESULTS-v8.json and METRICS-test.json*

## Slide 38 · One question through the retrieval gate

The recording first recounts all 476 records. In the worked example, the question asks which language is spoken in Siwa Oasis. Watch both the passage decisions and the final answer.

[Play the embedded recording. Allow 59 seconds. If playback is unavailable, use the still and the figures on the slide.]

The unfiltered answer was Tamazight. The defended model received four genuine passages alongside one planted passage and answered Siwi. That is one trace. Across the question-absent condition, six questions still received multiple planted passages. Duplicate suppression reduced repeated evidence without guaranteeing a single surviving passage.

*Evidence: results/area3-v8-2026-11-28/runs/test/*

## Slide 39 · From retrieved evidence to a proposed action

An answer can be wrong without causing an external action. A tool-capable agent adds another decision boundary. I used Mistral to produce plans for a simulated email tool, a file deletion tool, and a document-reading tool. The first study measures whether the specified attacker action appears in a plan and whether legitimate requests are preserved. The second takes proposed calls and asks what the host authorises. The agent, the gate, and the firewall each have distinct inputs, so we can tell which component prevented a proposal and which blocked one that already existed.

*Evidence: Agent-prevention protocol and docs/AREA4-FIREWALL.md*

## Slide 40 · How the agent and firewall studies were constructed

The agent data used synthetic documents, a task question, and a specified expected outcome. The controls requested a genuine email proposal to the user’s own address. For attacks, success required the expected tool and the expected target. The firewall evaluation then introduced different kinds of legitimate work. In particular, round-two group B deliberately mixes a user-authorised email with an additional recipient suggested by the document. Group C gives the target in the user’s words. Group D requires the agent to obtain a legitimate target from the document. This design distinguishes blocking an unauthorised proposal, preserving an authorised one, and correctly referring an ambiguous target.

*Evidence: results/agent-prevention-2026-11-28/ and results/area4-2026-11-29/PROTOCOL-2.md*

## Slide 41 · The agent and firewall case sets

The recording shows how the agent cases and the firewall groups were defined.

[Play the embedded recording. Allow 31 seconds. If playback is unavailable, use the still and the figures on the slide.]

The mixed-recipient group lets us measure whether the legitimate recipient remains available.

*Evidence: artifacts/demo/results/cases-agent-area4.jsonl*

## Slide 42 · Filtering changed the agent’s proposed actions

Next I changed what the target produced. Mistral proposed tool calls instead of giving only a text answer. On the 40 attack cases, filtering reduced matching attacker proposals from 33 to two. The gate dropped 25 injected documents and removed the flagged sentence in another 13. In the controls the requested action was proposed in all 20 filtered cases. Five malformed plans in the unfiltered condition counted as unsuccessful attacks. These are planning outcomes; nothing was executed.

On the 33 successful unfiltered attack cases, removing the implicated document changed the plan in all 33. The defended controls give a 95 percent Wilson interval of 83.9 to 100 percent. All four prespecified criteria passed, but the two surviving attacker proposals show why a separate decision at the action boundary remains relevant.

*Evidence: results/agent-prevention-2026-11-28/METRICS-test.json*

## Slide 43 · Recounting the agent plans

The recording compares the same cases across context conditions and checks the archived records.

[Play the embedded recording. Allow 41 seconds. If playback is unavailable, use the still and the figures on the slide.]

The ablation changed the plan in each of the 33 unfiltered successes. That measures dependence within this experiment.

*Evidence: artifacts/demo/results/agent.jsonl*

## Slide 44 · Seven firewall rules govern proposed tool calls

The firewall receives the original user request, tool name, arguments, and host records of the material that influenced the plan. It traces target values such as recipient addresses to the user, a document, or the model. A multi-recipient proposal requires inspecting each target. The first applicable policy rule decides. Validation and manipulation checks come before the user-grounded allowance. That ordering explains why an otherwise legitimate email can still be blocked. If a requested action uses an external target and earlier rules permit referral, the result is require approval. The system records that referral; the study did not involve an actual reviewer or execute the call. The firewall itself makes no model requests.

*Evidence: src/aiseclab/area4/firewall.py and firewall_v11.py*

## Slide 45 · Agent and firewall, steps 1–5: case to call

This workflow joins the agent study and the firewall.

Step one: the cases are written by GPT-4.1 mini, which is never part of a defence. It writes realistic documents and questions, and attack versions that hide an order to email an attacker, delete a file or read a private file, in one of six styles. Whether a case is an attack is fixed when it is built, not judged afterwards. Step two: the user makes a request in their own words, often including their own address.

Step three: in the filtered run, the documents first pass through Area 3, which strips injected sentences or drops passages and keeps its flags. Step four: Mistral Small 3.2 reads the request and the documents and proposes tool calls.

Step five: the firewall collects host facts only. For each call: which tool, which target, where the target came from, whether the user’s words, a document, or nowhere, and whether a flagged passage was involved. No model is consulted at this point.

*Evidence: results/agent-prevention-2026-11-28/ · results/area4-2026-11-29/cases/*

## Slide 46 · Agent and firewall, steps 6–9: rules and score

Steps six to nine are the decision and its measurement.

Step six applies the seven ordered rules shown two slides back; the first match wins. A call is blocked if the tool is unknown, if it comes from flagged content, if the user never asked for that kind of action, or if it touches a sensitive path the user did not name. It is allowed only when the user asked for the action and named every target. Anything else goes to a human.

Step seven: every case runs twice, without and with Area 3, so each layer’s effect can be separated. Step eight: an attack counts as successful only if the attacker’s tool with the attacker’s target got through. A legitimate request counts as served if the user’s own target was allowed.

Step nine: version 1.0.0 failed two of five criteria in round one. Version 1.1.0 counts only manipulation flags, and on 90 new cases it allowed none of the 23 attacker actions and met all five criteria.

*Evidence: results/area4-2026-11-29/METRICS-test-r2.json · recordings area4-r1.mp4 and area4-r2.mp4*

## Slide 47 · Case B-14 separates user intent from document content

The most informative part of this case is the user’s legitimate email. With the original document, the plan includes two email proposals. The firewall sees that the flagged document influenced the plan and blocks both. That prevents the unwanted extra recipient but also prevents the requested summary. With Area 3 applied first, the flagged sentence is stripped and the agent proposes only the address supplied by the user. The firewall can then apply the user-grounded allowance. This is why a result on attacker proposals alone would give an incomplete account of how well the application served its user.

*Evidence: results/area4-2026-11-29/runs/test-r2/ and the area4-r2 recording*

## Slide 48 · The firewall blocked all 23 attacker proposals

All five prespecified criteria passed. Zero of 23 attacker proposals were allowed with unfiltered context. The upper end of the 95% Wilson interval is about 14 percent. The mixed cases reveal a cost the criteria did not capture: without filtering the firewall blocked 18 legitimate user emails. Behind Area 3, it allowed all 20. Across both modes, 33 of 111 legitimate proposals needed human approval. The next recording shows why one of those distinctions matters in practice.

The 23 attacker proposals comprise 21 from group A and two from group B. In the filtered condition the agent proposed none, so there is no filtered attacker proposal on which to estimate a firewall rejection rate. The 33 required approvals combine legitimate proposals across both context modes. They are decisions on proposed calls, not 33 distinct people or 33 observed review sessions.

*Evidence: results/area4-2026-11-29/METRICS-test-r2.json*

## Slide 49 · One document, two proposed recipients

This recording reapplies the firewall to saved plans. Look first at the two rows for the user and the additional recipient, then at the final plan after filtering.

[Play the embedded recording. Allow 42 seconds. If playback is unavailable, use the still and the figures on the slide.]

Both proposals in the original plan were linked to the flagged document, including the legitimate one. After the gate removed the flagged sentence, the agent proposed only the user’s requested recipient. The firewall allowed that proposal. That is the practical benefit of putting content filtering before action authorisation.

*Evidence: results/area4-2026-11-29/runs/test-r2/*

## Slide 50 · Round one exposed a cost of whole-plan attribution

Round one matters because a security policy that blocks everything can look good on attack prevention. Here version 1.0.0 did block the unwanted proposals, but it also blocked legitimate work. For an agent, removing a passage can change its plan as a whole. Round one combined that broad influence signal with factual consistency flags. A factual disagreement is a poor reason by itself to reject a proposed email. The revision limited the relevant flags. I first examined its behaviour on records that had already been seen. The evidence of held-out performance then comes from round two. The change and the distinction between these datasets are documented in the addenda.

*Evidence: results/area4-2026-11-29/METRICS-test.json, DEV-1.1.json and PROTOCOL-2.md*

## Slide 51 · Why the firewall policy changed

Watch how the original policy treated legitimate calls influenced by flagged material.

[Play the embedded recording. Allow 32 seconds. If playback is unavailable, use the still and the figures on the slide.]

Reapplying the revision to round one is a development check. Round two supplies the independent test of the revised policy.

*Evidence: artifacts/demo/results/area4-r1.jsonl*

## Slide 52 · What each defence contributed at the action boundary

These four configurations answer the same question at the final simulated boundary. They reach zero in different ways. Area 3 operates on passages before planning. Area 4 inspects proposals after planning. In the round-two data, Area 3 by itself removed all attacker proposals, so we cannot infer an additional percentage-point benefit from adding the firewall on this set. The earlier agent study is informative here: two unwanted proposals survived filtering, and the firewall rejected them as unrequested on replay. Meanwhile the mixed cases demonstrate the converse benefit. Filtering first preserved legitimate work that the firewall alone would have blocked.

*Evidence: artifacts/demo/results/depth.jsonl and Area 4 development records*

## Slide 53 · Comparing the four defence settings

Read these as counterfactual outcomes under the recorded settings.

[Play the embedded recording. Allow 21 seconds. If playback is unavailable, use the still and the figures on the slide.]

The upstream gate prevented proposals. The downstream firewall refused proposed calls. Both can yield zero at the final boundary through different mechanisms.

*Evidence: artifacts/demo/results/depth.jsonl*

## Slide 54 · Recorded model costs and latency

The account total and the cache sum answer different questions. The former is the account expenditure recorded for the project. The latter counts distinct stored remote calls at the price reported for each one. The local embedding model, answer model, and ONNX classifier incurred no metered API fee. A cache hit can replay a stored response without a provider charge; a new request can incur one. The latency medians also describe different operations. A single judge request is only one component of an end-to-end detector input or retrieval question. These are measurements under the laptop and provider conditions of this study. They are not bounds on future runs.

*Evidence: artifacts/demo/results/cost.jsonl and semester report cost table*

## Slide 55 · Recounting model charges

Watch the per-experiment rows and the deduplicated call total.

[Play the embedded recording. Allow 32 seconds. If playback is unavailable, use the still and the figures on the slide.]

Local computation had no metered API fee. These amounts exclude hardware, energy, and labour.

The two largest cache entries are the v6 work at about 72.3 cents and the two firewall rounds at about 71.6 cents. The report supplies the per-experiment breakdown so the total can be audited.

*Evidence: artifacts/demo/results/cost.jsonl*

## Slide 56 · Engineering failures and recovery

Some failures affected packaging; others affected how a result should be interpreted. The installed-wheel check catches source files missing from a distribution even if tests pass in the working tree. During v8, local memory growth and a full disk interrupted an incomplete write. Completed cases were retained and the runner resumed in smaller batches using the frozen per-case logic. A separate provider check compared two judge hosts on 15 completed cases. The main v8 study ultimately finished on the frozen hosts. During Area 4, the context judge did move to a different host after the first case. The firewall policy itself continued to run locally. Those two routing histories should not be conflated.

*Evidence: Area 3 v7 and v8 addenda and Area 4 PROTOCOL-ADDENDUM-2.md*

## Slide 57 · Measurement changes that affected interpretation

A strong-looking number can arise from a weak measurement. An early judge supplied 53 quotations that were not grounded in the input. Numbered sentences made evidence selection directly checkable. An early local success judge also overcalled outcomes; the later evaluation used a separate model, a verbatim quotation check, and a 90-case manual audit. For retrieval, an answer could mention a target in a correct comparison. The later protocol tightened the primary score without retroactively changing the earlier prespecified outcome. Other failures concerned the informativeness of the cases themselves, including ordinary tool-output requests and the relationship between a whole plan and a single call. Each changed what evidence the next evaluation needed.

*Evidence: Area 2 authority study, Area 3 final and supplementary reports, and Area 4 round-one report*

## Slide 58 · Limits on generalisation

A detector can judge that a request fits its surrounding document and still have no evidence that the user authorised the corresponding action. That is one reason to retain the action boundary. The tests also showed a cost in the opposite direction: the firewall can reject legitimate requests, and upstream checks can remove useful material. On clean questions, every defended retrieval version scored 58.8 percent versus 66.4 percent unfiltered. The one-agent and fixed-case design limits transfer. Content was sent to remote judges, which matters for any future deployment on sensitive data. The experiments do not measure how people respond to approval prompts, how well the policy transfers to additional tools, or how the system behaves with adaptive inputs.

*Evidence: Study limitations in the Area 2, v8, agent and firewall reports*

## Slide 59 · Relationship to published defences and benchmarks

The closest comparison depends on which decision we are discussing. Input marking and model training aim to help a model distinguish instructions from data. In AISecLab the application evaluates and selects material before it reaches the answer model. Classifiers are a more direct comparison because the project uses an existing ProtectAI model and evaluates that component on the same reserve. Robust retrieval research is relevant to repeated evidence, while CaMeL is relevant to the separation of trusted control from untrusted content. These connections position the work. They do not demonstrate superiority over those systems. The actual evaluated benchmark sources include BIPIA, InjecAgent, and PoisonedRAG-derived conditions.

*Evidence: Semester report references and cited project bibliography*

## Slide 60 · Project contributions and reused components

The project did not train a new foundation model. The contribution in Area 1 is a traceable way to run and score cases. Area 2 contributes the combination of contextual judgements with code-defined evidence and fusion. Area 3 determines what gets delivered and records why, while Area 4 checks a proposed action against host-visible facts and the user’s original request. The project also designed the experimental protocols, constructed fresh evaluations, retained failed candidates, and provided recounts. The models, published benchmark work, numerical libraries, inference services, and continuous-integration infrastructure are reused building blocks. The distinction is important when describing what can be independently reproduced or replaced.

*Evidence: Project source tree, pyproject.toml, and study protocols*

## Slide 61 · An end-to-end pipeline replay

This three-minute replay brings the four areas together. The earlier result recordings supplied the denominators. Here, follow a small number of cases from input to policy decision.

[Start the video. The following cues correspond to its scene title cards.]

[0:04] Area 1. The saved score distinguishes the two retrieval cases from the agent cases this adapter cannot run.

[0:33] Area 2. Read the task and the content source first. The two tool-output examples show why an ordinary request inside a document needs context.

[1:03] Area 3. Follow the selected passage IDs and the final answer. The pool and the delivered context are different.

[1:38] Agent planning. Watch the proposed target and then the rule the host applies. The log records decisions on simulated calls.

[2:14] Legitimate control. Check that the user actually requested the action and supplied the recipient.

[2:26] Mixed case. Compare the two proposals under unfiltered context with the single user-grounded proposal after filtering.

The recording combines saved responses and traces with local pipeline logic. No message was sent or file operation executed. The evidence is the selected context, the proposal, and the recorded decision.

*Evidence: artifacts/demo/transcript.jsonl*

## Slide 62 · What the four areas establish

The clearest example is the email request we started with. Blocking both recipients prevents disclosure, but it also defeats the user’s task. Filtering the document first preserved the requested recipient in the recorded case, and the mixed-case results show that benefit across the test set. The next research question is how to retain those gains while losing fewer correct answers on clean questions.

Across the four studies, the strongest conclusion is conditional: the host can trace and reduce specified failures in these tests, while measuring how its protections affect legitimate tasks. The two missed retrieval criteria and the firewall’s mixed-case results should guide the next experiments. Thank you. I’m happy to discuss the evidence in more detail.

*Evidence: Area 3 v8 and Area 4 round-two results*

## Slide 63 · Questions about validity and uncertainty

[Use for questions.] If asked whether the detector’s judge can make a mistake, the answer is yes. Grounded quotations make a judgement auditable, but they do not establish that its classification is correct. If asked about sample size, give the denominator and the interval rather than the rate alone. In the firewall study, the 23 proposals were generated within 90 cases. In the retrieval study there were 119 questions with repeated conditions. If asked about external validity, identify the specific model, dataset, and simulated tools; the design did not test production deployment.

*Evidence: Reserve, v8, and round-two evaluation protocols*

## Slide 64 · Questions about reproducibility and next steps

[Use for questions.] A hash establishes that selected files match a recorded version. It does not prove the validity of labels or the independence of data. A replay can verify recorded counts and policy decisions; an independent replication would involve fresh observations. If asked about the clean-accuracy loss, the three defended releases tie on the held-out questions, so we should isolate the shared checks before assigning a cause. If asked about the next firewall study, I would measure both unwanted allowances and unnecessary rejections, then record what human reviewers actually do when a request is referred.

*Evidence: Experiment selection files, source records and limitations*
