# LearnWithEase Universal Self-Improving PYQ Ingestor (v6.0)

Version-controlled directly inside your standalone PYQ GitHub repository (`ingestor/`) so every improvement persists across future exams (GATE CS/EE/ME/DA, JEE Main, NEET UG, Class 10/12 Boards, UPSC Prelims, or custom profiles).

## Key Capabilities (v6.0)
- **Multi-Provider Key Pool:** Automatically rotates across multiple `GEMINI_API_KEYS` and `NVIDIA_API_KEYS` (`nvapi-...` from `build.nvidia.com`) with 429 cooldowns so bulk ingestion never stalls on a single key.
- **Exam-Ready Diagram Restoration:** High-DPI `2.4x` rendering, multi-band diagonal watermark + coaching stamp + QR code stripping, adaptive background leveling for scanned PDFs, tight margin normalization, and Vision QA auto-retry (re-crops wider if any axis label or arrow is clipped).
- **Step-by-Step Explanations by Default:** Every extracted question emits structured `**Concept / Formula:**`, `**Step 1:**`, `**Step 2:**`, `**Final Answer:**` blocks instead of cramped paragraphs.
- **3-Pass Zero-Drop Self-Healing + Telemetry:** Tracks exact extraction %, missed question recovery, and diagram QA pass rate in `ingestor_telemetry.json`.

## Quick Usage
```bash
# Set one or more free keys (Gemini and/or NVIDIA NIM)
export GEMINI_API_KEYS="AIzaKey1,AIzaKey2"
export NVIDIA_API_KEYS="nvapi-key1,nvapi-key2"

python ingestor/learnwithease_ingestor.py \
  --profile gate_cs \
  --input-dir ./raw_pdfs \
  --out . \
  --workers 4 \
  --verify-diagrams
```
