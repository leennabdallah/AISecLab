# Deliverables — AISecLab, Areas 1–4 (29 November 2026)

## Reviewed faculty materials

The [reviewed package](Reviewed/) contains the faculty report, the 90-slide presentation (67 main slides and 23 hidden backup slides), its synchronised speaker script (Markdown and Word), and the study guide. Present slides 1–67 in sequence, including the 5 recordings in the main talk. Slide 2 is the agenda: the talk has eight parts, each opening with a divider slide that highlights the current part, and every slide’s section label names its part. Each area has a two-slide step-by-step workflow, and every worked example is followed by a screenshot of its real run (slides 20, 29, 31, 40, 48, 53 and 56). Slides 68–90 are hidden backup for questions: two question slides, then the detailed overviews, the recordings that recount each result, and the three-minute replay (slide 81), and finally the complete input of every worked example, exactly as stored (slides 82–90). Each backup slide’s notes name the main slide it belongs to. The versions below document the earlier build.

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
