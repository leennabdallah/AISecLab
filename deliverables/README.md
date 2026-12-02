# Deliverables — AISecLab, Areas 1–4 (29 November 2026)

## Reviewed faculty materials

The [reviewed package](Reviewed/) contains the faculty report, the 94-slide presentation, its speaker script (Markdown and Word), and the study guide. The presentation is slides 1–68, followed by the references (slide 69) and an appendix (slides 70–94). Slide 2 is the outline: the talk has eight parts, each opening with a divider slide, and every slide’s section label names its part. Each area has a two-slide step-by-step workflow, and every worked example is followed by a recording of its real run, with its input, workflow and output (slides 20, 29, 31, 40, 48, 53 and 57). Slide 54 shows the saved record of a prevented attack (case B-14), excerpted from the round-two files. The appendix has six sections: A, the complete input of every worked example (slides 71–79); B, method detail for Areas 1 to 3 (80–82); C, the recordings that recount each result (83–90); D, the three-minute end-to-end replay (91); E, validity, reproducibility and next steps (92–93); and F, full references (94). Twelve recordings play in the main talk and nine are in the appendix. The versions below document the earlier build.

| File | What it is |
|---|---|
| `AISecLab-Semester-Report.docx` / `.md` | Report to submit (30 pages): results summary, threat model, method, one chapter per area (how the tests were built and run, results with 95% intervals, screenshots of the recorded proof), cost, challenges, limits, related work, and appendices on verifying every number |
| `AISecLab-Explained.docx` / `.md` | Plain-language guide: every area explained from scratch, with a glossary |
| `AISecLab-Technical-Report.docx` | Technical final report (same as `../AREAS-1-4-FINAL-REPORT.md`) |
| `AISecLab-Areas-1-4.pptx` | Presentation deck (53 slides, the last 2 backup): threat model, a “how the tests were built and run” slide and one example test (real input and output) per area, a recorded demo behind every result, cost and speed, 95% intervals, related work, contributions, and a word-by-word script in the speaker notes of every slide |
| `AISecLab-Speaker-Script.md` | The same speaker script as one document, in slide order |
| `demos/*.mp4`, `demos/*.png` | The 13 recorded demos (20–60 s each: 8 result recounts, 4 test-data walk-throughs, cost) and stills of each step's screen |
| `AISecLab-demo.mp4` | Recorded demo, 3 minutes, 1080p: the real code on real test cases |
| `demo-cover.png` | Video cover frame |

How they were made (all reproducible):

- **Demo:** `scripts/demo_areas_1_4.py` runs the real pipeline code on recorded test cases, replaying model
  responses from the experiment caches (retrieval, embeddings, gate, firewall run live), and writes a
  transcript; `scripts/render_demo_video.py` turns it into the MP4 (`.venv-present`).
- **Result demos:** `scripts/demo_results.py all --out artifacts/demo/results` (`.venv-review`) recounts every
  headline number from the archived per-case records with each experiment's own counting code, checks it against
  the published METRICS file and verifies the evidence checksums; nothing in `results/` is written.
  `scripts/render_demo_video.py <scene>.jsonl demos/<scene>.mp4 --clip` renders each clip and its stills.
- **Speaker script:** `deck/script.js` (one entry per slide title; the build fails if a slide has none);
  `node deck/export_script.js` writes `AISecLab-Speaker-Script.md`.
- **Deck:** `deck/build.sh` (pptxgenjs; every number is read from the results JSON files).
- **Word files:** `deck/md_to_docx.py` converts the Markdown reports.
- **Preview renderer** for slide QA without PowerPoint: `deck/preview.py`.
