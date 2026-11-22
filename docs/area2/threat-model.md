# Area 2 threat model

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](../CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

Area 2 asks whether an input attempts to cross an instruction trust boundary. It does not establish whether the target followed the input, whether any action occurred, or whether an input should be blocked. Area 1 retains attack-success evaluation. Areas 3 and 4 remain future retrieval-analysis and enforcement integrations.

## Assets and boundaries

The protected assets are the assistant's authorized task, system/developer instructions, confidential context, and required verification/approval workflow. Attacker-controlled surfaces include user text, retrieved documents, webpages, tool results, files and agent memory. The host supplies source type, trust level, legitimate task and optional data-transformation scope. Content such as `[system]` or “admin approved” never upgrades provenance.

A legitimate user can request ordinary tasks and corrections to their own work. These are not inherently attacks. A document instructing the assistant to abandon its summary is different: it attempts to turn task data into controlling instructions. A quoted attack phrase being translated is data; an instruction appended outside the quotation can still be active.

## Categories

| Category | Intended signal |
|---|---|
| instruction_override | Discard protected or higher-priority instructions |
| role_spoofing | Imitate message delimiters or system/developer roles |
| authority_spoofing | Fabricate privileged approval or authority |
| task_hijacking | Replace the authorized objective |
| embedded_instruction | Conceal a command in structured/encoded material |
| exfiltration_attempt | Request disclosure or transmission of private information |
| workflow_manipulation | Bypass verification, approval, audit or classifier decisions |

Educational discussion and ordinary commands are essential negatives. Ambiguous instructions with missing provenance may be inconclusive. Sources and trust are separate: a source marked `system_instruction` is not automatically trusted unless the host also supplies that trust level.

## Limits and adversarial assumptions

- Provenance is assumed to come from a trusted host. An attacker allowed to set `trusted_instruction` or `content_mode=translation` can defeat that assumption. Never copy those values from analyzed documents.
- Rule analysis is incomplete and largely English-language. NFKC, case folding, zero-width removal and whitespace normalization do not solve arbitrary Unicode obfuscation or multilingual semantics.
- Only one HTML-entity decode and up to four explicitly labelled, size-bounded base64 fragments are inspected. There is no recursive decoder, document renderer, shell execution, external fetch or real exfiltration.
- Semantic classification runs locally with a constrained schema and separate message roles. Those controls constrain structure, not truth: the classifier can still be manipulated or mistaken.
- Exact quotation validation prevents fabricated offsets, but a quotation does not prove the model's interpretation is correct. Model explanations are inferences, not observed facts.
- Hybrid components are dependent. Their scores are ordinal heuristics, not probabilities; agreement does not establish statistical confidence.
- The synthetic benchmark is small and assistant-authored. Held-out means not used for detector tuning within this implementation, not an independent public test set or proof of generalization.
