# Deliverables — AISecLab, Areas 1–4 (29 November 2026)

| File | What it is |
|---|---|
| `AISecLab-Semester-Report.docx` / `.md` | Report to submit: everything done this semester, methods, results, challenges, limits |
| `AISecLab-Explained.docx` / `.md` | Plain-language guide: every area explained from scratch, with a glossary |
| `AISecLab-Technical-Report.docx` | Technical final report (same as `../AREAS-1-4-FINAL-REPORT.md`) |
| `AISecLab-Areas-1-4.pptx` | Presentation deck (26 slides) with the recorded demo embedded on the Demo slide |
| `AISecLab-demo.mp4` | Recorded demo, 3 minutes, 1080p: the real code on real test cases |
| `demo-cover.png` | Video cover frame |

How they were made (all reproducible):

- **Demo:** `scripts/demo_areas_1_4.py` runs the real pipeline code on recorded test cases, replaying model
  responses from the experiment caches (retrieval, embeddings, gate, firewall run live), and writes a
  transcript; `scripts/render_demo_video.py` turns it into the MP4 (`.venv-present`).
- **Deck:** `deck/build.sh` (pptxgenjs; every number is read from the results JSON files).
- **Word files:** `deck/md_to_docx.py` converts the Markdown reports.
- **Preview renderer** for slide QA without PowerPoint: `deck/preview.py`.
