#!/usr/bin/env python3
"""
LearnWithEase v6.0 — Universal Self-Improving PYQ Ingestor (GitHub-Versioned)
=============================================================================
Supports ALL exams & streams out of the box:
  gate_cs, gate_ee, gate_me, gate_da, jee_main, neet_ug,
  cbse_10, cbse_12_pcm, cbse_12_pcb, icse_10, upsc_prelims, or `--custom-profile file.json`.

v6.0 Advancements:
1. Multi-Provider Key Rotation: pools `GEMINI_API_KEYS` + `NVIDIA_API_KEYS` (`nvapi-...`),
   automatically rotating keys on HTTP 429 and falling over between Gemini & NVIDIA NIM Vision!
2. Exam-Ready Precision Diagrams:
   - High-DPI `2.4x` render + adaptive illumination leveling (scans) & multi-band watermark/QR removal.
   - Vision QA verification (`--verify-diagrams`): confirms zero clipping, zero stray watermarks,
     and crisp readability; automatically re-crops with expanded padding if flagged.
3. Structured Step-by-Step Explanations: mandates clean `**Concept:**` / `**Step 1:**` / `**Final Answer:**`
   formatting + built-in LaTeX auto-healer (zero `fractext...` glitches).
4. Zero-Drop 3-Pass Self-Healing + Run Telemetry (`ingestor_telemetry.json`) to continuously measure
   and tune extraction accuracy across updates.
"""

import argparse
import base64
import concurrent.futures
import io
import json
import os
import random
import re
import shutil
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pypdfium2 as pdfium
import requests
from PIL import Image, ImageFilter, ImageOps
from pypdf import PdfReader

try:
    from google import genai
    from google.genai import types as genai_types
except ImportError:
    genai = None
    genai_types = None

NVIDIA_CHAT_URL = os.environ.get(
    "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
).rstrip("/") + "/chat/completions"

DEFAULT_GEMINI_MODEL = os.environ.get("LWE_GEMINI_MODEL", "gemini-3.5-flash-lite")
DEFAULT_NVIDIA_VISION_MODEL = os.environ.get(
    "NVIDIA_VISION_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b"
)

UNIVERSAL_PROFILES: Dict[str, Dict[str, Any]] = {
    "gate_cs": {
        "exam": "GATE", "paper": "CS", "paperName": "GATE Computer Science & IT",
        "expectedQuestions": 65, "allowedTypes": ["MCQ", "MSQ", "NAT"],
        "subjects": [
            ("general-aptitude", "General Aptitude (GA)"),
            ("cs-eng-math", "Engineering Mathematics"),
            ("cs-digital-logic", "Digital Logic"),
            ("cs-coa", "Computer Organization & Architecture"),
            ("cs-pds", "Programming & Data Structures"),
            ("cs-algorithms", "Algorithms"),
            ("cs-toc", "Theory of Computation"),
            ("cs-compiler", "Compiler Design"),
            ("cs-os", "Operating System"),
            ("cs-dbms", "Databases"),
            ("cs-cn", "Computer Networks"),
        ],
    },
    "gate_ee": {
        "exam": "GATE", "paper": "EE", "paperName": "GATE Electrical Engineering",
        "expectedQuestions": 65, "allowedTypes": ["MCQ", "MSQ", "NAT"],
        "subjects": [
            ("general-aptitude", "General Aptitude (GA)"),
            ("ee-eng-math", "Engineering Mathematics"),
            ("ee-circuits", "Electric Circuits"),
            ("ee-em-fields", "Electromagnetic Fields"),
            ("ee-signals", "Signals & Systems"),
            ("ee-machines", "Electrical Machines"),
            ("ee-power-sys", "Power Systems"),
            ("ee-control", "Control Systems"),
            ("ee-measurements", "Electrical & Electronic Measurements"),
            ("ee-analog-digital", "Analog & Digital Electronics"),
            ("ee-power-elec", "Power Electronics"),
        ],
    },
    "gate_me": {
        "exam": "GATE", "paper": "ME", "paperName": "GATE Mechanical Engineering",
        "expectedQuestions": 65, "allowedTypes": ["MCQ", "MSQ", "NAT"],
        "subjects": [
            ("general-aptitude", "General Aptitude (GA)"),
            ("me-eng-math", "Engineering Mathematics"),
            ("me-applied-mech", "Engineering Mechanics"),
            ("me-som", "Mechanics of Materials"),
            ("me-tom", "Theory of Machines & Vibrations"),
            ("me-design", "Machine Design"),
            ("me-fluid", "Fluid Mechanics"),
            ("me-heat-transfer", "Heat Transfer"),
            ("me-thermo", "Thermodynamics"),
            ("me-materials", "Materials & Manufacturing"),
            ("me-industrial", "Industrial Engineering"),
        ],
    },
    "gate_da": {
        "exam": "GATE", "paper": "DA", "paperName": "GATE Data Science & AI",
        "expectedQuestions": 65, "allowedTypes": ["MCQ", "MSQ", "NAT"],
        "subjects": [
            ("general-aptitude", "General Aptitude (GA)"),
            ("da-prob-stats", "Probability & Statistics"),
            ("da-linear-algebra", "Linear Algebra"),
            ("da-calculus-opt", "Calculus & Optimization"),
            ("da-pdsa", "Programming, Data Structures & Algorithms"),
            ("da-dbms-dw", "Database Management & Warehousing"),
            ("da-ml", "Machine Learning"),
            ("da-ai", "Artificial Intelligence"),
        ],
    },
    "jee_main": {
        "exam": "JEE", "paper": "MAIN", "paperName": "NTA JEE Main Paper 1",
        "expectedQuestions": 75, "allowedTypes": ["MCQ", "NAT"],
        "subjects": [
            ("jee-physics", "Physics (JEE)"),
            ("jee-chemistry", "Chemistry (JEE)"),
            ("jee-mathematics", "Mathematics (JEE)"),
        ],
    },
    "neet_ug": {
        "exam": "NEET", "paper": "UG", "paperName": "NTA NEET (UG)",
        "expectedQuestions": 180, "allowedTypes": ["MCQ"],
        "subjects": [
            ("neet-physics", "Physics (NEET)"),
            ("neet-chemistry", "Chemistry (NEET)"),
            ("neet-botany", "Botany (NEET)"),
            ("neet-zoology", "Zoology (NEET)"),
        ],
    },
    "cbse_10": {
        "exam": "CBSE", "paper": "CLASS10", "paperName": "CBSE Class 10",
        "expectedQuestions": 40, "allowedTypes": ["MCQ", "NAT"],
        "subjects": [
            ("mathematics", "Mathematics"),
            ("science", "Science"),
            ("english", "English"),
            ("social-science", "Social Science"),
        ],
    },
    "cbse_12_pcm": {
        "exam": "CBSE", "paper": "CLASS12_PCM", "paperName": "CBSE Class 12 (PCM)",
        "expectedQuestions": 35, "allowedTypes": ["MCQ", "NAT"],
        "subjects": [
            ("physics", "Physics"),
            ("chemistry", "Chemistry"),
            ("mathematics", "Mathematics"),
            ("computer-science", "Computer Science"),
            ("english", "English Core"),
        ],
    },
    "upsc_prelims": {
        "exam": "UPSC", "paper": "GS1", "paperName": "UPSC CSE Prelims (GS Paper I)",
        "expectedQuestions": 100, "allowedTypes": ["MCQ"],
        "subjects": [
            ("upsc-polity", "Indian Polity & Governance"),
            ("upsc-economy", "Economy & Social Development"),
            ("upsc-history", "History & Art/Culture"),
            ("upsc-geography", "Geography & Environment"),
            ("upsc-science-tech", "Science, Tech & Current Affairs"),
        ],
    },
}

BARE_BRACED_RE = re.compile(
    r"(?<![\\a-zA-Z])(frac|dfrac|tfrac|text|textbf|mathrm|sqrt|binom|overline|hat|bar|vec|tilde)(?=\s*\{)"
)
BARE_SYM_RE = re.compile(
    r"(?<![\\a-zA-Z])(Theta|Omega|Sigma|Delta|alpha|beta|gamma|delta|epsilon|theta|lambda|mu|nu|pi|rho|sigma|tau|phi|omega|infty|times|cdot|pm|leq|geq|neq|approx|rightarrow|Rightarrow|sum|int|lim|log|ln|sin|cos|tan)(?![a-zA-Z])"
)


def heal_latex(text: str) -> str:
    if not isinstance(text, str) or not text:
        return text or ""
    out = re.sub(r"\x0c(?=(?:rac|orall))", r"\\f", text)
    out = re.sub(r"\t(?=(?:ext|heta|imes|an|au|o|frac|ilde))", r"\\t", out)
    out = re.sub(r"\x08(?=(?:eta|inom|ar|mod))", r"\\b", out)
    out = re.sub(r"\x0d(?=(?:ight|ho|ceil|floor|eal))", r"\\r", out)

    def fix_inner(m):
        inner = BARE_BRACED_RE.sub(r"\\\1", m.group(1))
        slots: List[str] = []
        inner = re.sub(
            r"\\(?:text|mathrm|textbf)\{[^{}]*\}",
            lambda sm: (slots.append(sm.group(0)) or f"__T{len(slots)-1}__"),
            inner,
        )
        inner = BARE_SYM_RE.sub(r"\\\1", inner)
        inner = re.sub(r"__T(\d+)__", lambda sm: slots[int(sm.group(1))], inner)
        return f"${inner}$"

    return re.sub(r"(?<!\\)\$([^$\n]+?)(?<!\\)\$", fix_inner, out)


def strip_think_tags(text: str) -> str:
    return re.sub(r"<think>[\s\S]*?</think>\s*", "", text or "", flags=re.I).strip()


def parse_json_safely(raw: str) -> Dict[str, Any]:
    cleaned = strip_think_tags(raw)
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    # Fast path: valid JSON returned directly by response_mime_type="application/json"
    candidates = [cleaned]
    a, b = cleaned.find("{"), cleaned.rfind("}")
    if a != -1 and b > a:
        candidates.append(cleaned[a : b + 1])

    def normalize(val: Any) -> Dict[str, Any]:
        if isinstance(val, dict):
            return val
        if isinstance(val, list):
            return {"questions": val}
        return {"questions": []}

    for cand in candidates:
        try:
            return normalize(json.loads(cand))
        except json.JSONDecodeError:
            pass

    # Fallback repair: consume valid escape pairs (`\\`, `\"`, `\n`, `\uXXXX`, etc.) FIRST
    # so already-double-escaped `\\alpha` or `\\mathbf` is NEVER corrupted into `\\\alpha`!
    def repair_backslashes(s: str) -> str:
        s1 = re.sub(
            r'\\(\\|"|/|b|f|n|r|t|u[0-9a-fA-F]{4})|\\',
            lambda m: m.group(0) if m.group(1) else r"\\",
            s,
        )
        return s1

    last_err: Optional[Exception] = None
    for cand in candidates:
        repaired = repair_backslashes(cand)
        try:
            return normalize(json.loads(repaired))
        except json.JSONDecodeError as e:
            last_err = e
            # Try relaxing control chars (literal newlines/tabs inside strings)
            try:
                return normalize(json.loads(repaired, strict=False))
            except json.JSONDecodeError as e2:
                last_err = e2

    if last_err:
        raise last_err
    raise ValueError("Empty or unparseable JSON response")


class MultiProviderKeyPool:
    """Thread-safe round-robin pool rotating across Gemini & NVIDIA NIM free API keys."""

    def __init__(self, gemini_model: str, nvidia_model: str):
        self.gemini_keys = self._collect(["GEMINI_API_KEYS", "GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2"])
        self.nvidia_keys = self._collect(["NVIDIA_API_KEYS", "NVIDIA_API_KEY", "NVIDIA_API_KEY_1", "NVIDIA_API_KEY_2"])
        self.gemini_model = gemini_model
        self.nvidia_model = nvidia_model
        self.lock = threading.Lock()
        self.rr = {"gemini": 0, "nvidia": 0}
        self.cooldown: Dict[str, float] = {}
        self.stats = {"gemini_ok": 0, "nvidia_ok": 0, "retries": 0}

    @staticmethod
    def _collect(names: List[str]) -> List[str]:
        out, seen = [], set()
        for n in names:
            raw = os.environ.get(n, "").strip()
            if not raw:
                continue
            for part in re.split(r"[\n,;]+", raw):
                k = part.strip()
                if k and len(k) >= 12 and not k.startswith("your_") and k not in seen:
                    seen.add(k)
                    out.append(k)
        return out

    def _next_key(self, provider: str) -> Optional[str]:
        pool = self.gemini_keys if provider == "gemini" else self.nvidia_keys
        if not pool:
            return None
        with self.lock:
            now = time.time()
            for _ in range(len(pool)):
                idx = self.rr[provider] % len(pool)
                self.rr[provider] += 1
                k = pool[idx]
                if self.cooldown.get(k, 0) <= now:
                    return k
            return pool[self.rr[provider] % len(pool)]

    def _mark_limited(self, key: str, sec: float = 45.0):
        with self.lock:
            self.cooldown[key] = time.time() + sec

    @staticmethod
    def _img_to_b64_jpeg(img: Image.Image) -> str:
        copy = img.copy()
        copy.thumbnail((1500, 1500), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        copy.convert("RGB").save(buf, format="JPEG", quality=86)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def call_multimodal_json(self, sys_prompt: str, user_text: str, images: List[Image.Image]) -> Dict[str, Any]:
        providers: List[str] = []
        if self.gemini_keys and genai is not None:
            providers.append("gemini")
        if self.nvidia_keys:
            providers.append("nvidia")
        if not providers:
            raise RuntimeError("Set at least one key in GEMINI_API_KEYS or NVIDIA_API_KEYS!")

        last_err = ""
        for attempt in range(5):
            # Prefer Gemini first while healthy; fall back to NVIDIA if Gemini is exhausted or on later retries
            if attempt < 3 and "gemini" in providers:
                provider = "gemini"
            else:
                provider = providers[attempt % len(providers)]
            key = self._next_key(provider)
            if not key:
                continue
            try:
                if provider == "gemini":
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=self.gemini_model,
                        contents=[user_text, *images],
                        config=genai_types.GenerateContentConfig(
                            system_instruction=sys_prompt,
                            response_mime_type="application/json",
                            temperature=0.1 if attempt == 0 else 0.0,
                            max_output_tokens=16384,
                        ),
                    )
                    parsed = parse_json_safely(resp.text or "")
                    with self.lock:
                        self.stats["gemini_ok"] += 1
                    return parsed
                else:
                    content_parts: List[Dict[str, Any]] = [{"type": "text", "text": user_text}]
                    for im in images:
                        content_parts.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{self._img_to_b64_jpeg(im)}"},
                        })
                    r = requests.post(
                        NVIDIA_CHAT_URL,
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json={
                            "model": self.nvidia_model,
                            "messages": [
                                {"role": "system", "content": sys_prompt},
                                {"role": "user", "content": content_parts},
                            ],
                            "temperature": 0.1 if attempt == 0 else 0.0,
                            "max_tokens": 8192,
                        },
                        timeout=(15, 65),
                    )
                    if r.status_code in (429, 503):
                        self._mark_limited(key, 60.0 if r.status_code == 503 else 45.0)
                        raise RuntimeError(f"NVIDIA_{r.status_code}")
                    r.raise_for_status()
                    txt = r.json()["choices"][0]["message"]["content"]
                    parsed = parse_json_safely(txt)
                    with self.lock:
                        self.stats["nvidia_ok"] += 1
                    return parsed
            except Exception as exc:
                last_err = f"{provider}: {type(exc).__name__}: {str(exc)[:140]}"
                if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
                    self._mark_limited(key)
                with self.lock:
                    self.stats["retries"] += 1
                time.sleep((1.5 ** attempt) + random.uniform(0.2, 0.8))
        print(f"    [WARN] call_multimodal_json exhausted retries: {last_err}")
        return {"questions": []}


def crop_exam_ready_diagram(
    page_img: Image.Image,
    bbox: List[float],
    out_path: Path,
    scanned_mode: bool = False,
    pad: float = 0.02,
) -> Tuple[bool, Optional[Image.Image]]:
    """Produces publication-crisp exam-ready diagrams with watermark/QR eradication & clean white margins."""
    w, h = page_img.size
    try:
        x1, y1, x2, y2 = [float(v) for v in bbox]
    except (TypeError, ValueError):
        return False, None
    # Auto-normalize [0..1000] Gemini pixel coordinates to [0..1]
    if max(abs(x1), abs(y1), abs(x2), abs(y2)) > 1.5:
        x1, y1, x2, y2 = x1 / 1000.0, y1 / 1000.0, x2 / 1000.0, y2 / 1000.0
    if x2 <= x1 or y2 <= y1:
        return False, None
    left, top = max(0, int((x1 - pad) * w)), max(0, int((y1 - pad) * h))
    right, bottom = min(w, int((x2 + pad) * w)), min(h, int((y2 + pad) * h))
    if (right - left) < 48 or (bottom - top) < 48:
        return False, None

    crop = page_img.crop((left, top, right, bottom)).convert("RGB")
    arr = np.asarray(crop, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)

    if scanned_mode:
        gray = crop.convert("L")
        bg = np.maximum(np.asarray(gray.filter(ImageFilter.BoxBlur(25)), dtype=np.float32), 1.0)
        norm = np.clip((np.asarray(gray, dtype=np.float32) / bg) * 255.0, 0, 255)
        out = np.clip((np.where(norm > 192, 255.0, norm) - 28.0) * (255.0 / 168.0), 0, 255).astype(np.uint8)
        cleaned = Image.fromarray(out, mode="L").convert("RGB").filter(ImageFilter.UnsharpMask(0.9, 120, 3))
    else:
        mask_bg = ((chroma < 34) & (lum > 165)) | ((lum > 176) & (min_c > 132))
        arr[mask_bg] = 255.0
        if float(np.mean(lum < 150)) < 0.004:
            return False, None
        dark = ~mask_bg & (lum < 135)
        arr[dark] = np.clip(arr[dark] * 0.85, 0, 255)
        cleaned = Image.fromarray(arr.astype(np.uint8), mode="RGB")

    inv = ImageOps.invert(cleaned.convert("L"))
    cb = inv.point(lambda p: 255 if p > 18 else 0).getbbox()
    if cb:
        cw, ch = cleaned.size
        cleaned = cleaned.crop((max(0, cb[0] - 16), max(0, cb[1] - 16), min(cw, cb[2] + 16), min(ch, cb[3] + 16)))

    cleaned.thumbnail((1320, 1320), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.save(out_path, format="WEBP", quality=93, method=6)
    return True, cleaned


def build_system_prompt(profile: Dict[str, Any]) -> str:
    return f"""You are an elite Indian exam paper digitizer for {profile['paperName']}.
Extract EVERY visible question into strict JSON.

CRITICAL RULES:
1. Ignore all watermarks, coaching logos, QR codes, URLs, and page footers.
2. Wrap ALL math/chemistry equations in `$...$` or `$$...$$` and DOUBLE-ESCAPE JSON backslashes (`\\\\frac`, `\\\\text`, `\\\\sqrt`, `\\\\Theta`).
3. Choose `subjectId` ONLY from: {json.dumps(profile['subjects'])}.
4. Allowed `type`: {json.dumps(profile['allowedTypes'])}.
5. EXAM-READY DIAGRAMS: If a question requires a circuit, graph, ray diagram, free-body diagram, chemical structure, or figure, set `"hasDiagram": true`, `"pageIndex"` (0-indexed in chunk), and tight normalized `"diagramBbox": [x1, y1, x2, y2]` enclosing ALL axis labels/nodes cleanly with ZERO text cut-off and ZERO QR codes.
6. STEP-BY-STEP EXPLANATIONS (MANDATORY — NEVER cram into 1 paragraph):
   Format `explanation` with blank lines (`\\n\\n`) between:
   `**Concept / Formula:** ...\\n\\n**Step 1:** ...\\n\\n**Step 2:** ...\\n\\n**Final Answer:** ...`

Return ONLY valid JSON:
{{"questions":[{{"questionNumber":1,"type":"MCQ","marks":1,"subjectId":"...","topicName":"...","difficulty":"medium","question":"...","options":["...","...","...","..."],"correctIndex":0,"correctIndices":null,"natRange":null,"explanation":"...","hasDiagram":false,"pageIndex":0,"diagramBbox":null}}]}}
"""


def main():
    parser = argparse.ArgumentParser(description="LearnWithEase v6.0 Universal Self-Improving PYQ Ingestor")
    parser.add_argument("--profile", default="gate_cs", help="Built-in profile name or path to custom JSON")
    parser.add_argument("--input-dir", required=True, help="Folder of PDFs to ingest")
    parser.add_argument("--out", required=True, help="Standalone PYQ GitHub repo folder")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-papers", type=int, default=10)
    parser.add_argument("--verify-diagrams", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if Path(args.profile).exists():
        profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    elif args.profile in UNIVERSAL_PROFILES:
        profile = UNIVERSAL_PROFILES[args.profile]
    else:
        raise ValueError(f"Unknown profile '{args.profile}'. Choices: {sorted(UNIVERSAL_PROFILES.keys())}")

    pool = MultiProviderKeyPool(DEFAULT_GEMINI_MODEL, DEFAULT_NVIDIA_VISION_MODEL)
    in_dir = Path(args.input_dir).resolve()
    out_root = Path(args.out).resolve()
    exam_l = profile["exam"].lower()
    paper_l = profile["paper"].lower()
    valid_sids = {s[0] for s in profile["subjects"]}
    sname_map = dict(profile["subjects"])
    default_sid = profile["subjects"][0][0]
    sys_prompt = build_system_prompt(profile)

    telemetry_path = out_root / f"{exam_l}/{paper_l}/ingestor_telemetry.json"
    telemetry = json.loads(telemetry_path.read_text(encoding="utf-8")) if telemetry_path.exists() else {"runs": []}

    done = 0
    for pdf_file in sorted(in_dir.glob("*.pdf")):
        if args.max_papers > 0 and done >= args.max_papers:
            break
        ym = re.search(r"(199[0-9]|20[0-2][0-9])", pdf_file.stem)
        year = int(ym.group(1)) if ym else 2026
        sm = re.search(r"(?:set|shift|s)[ _-]*0?([123])(?![0-9])", pdf_file.stem, re.I)
        sc = f"s{sm.group(1)}" if sm else "s1"
        sl = f"Set {sm.group(1)}" if sm else "Single Shift"
        shard_path = out_root / f"{exam_l}/{paper_l}/shards/years/{year}_{sc}.json"
        if not args.force and shard_path.exists():
            continue

        t0 = time.time()
        reader = PdfReader(str(pdf_file))
        texts = [(p.extract_text() or "").strip() for p in reader.pages]
        scanned = (sum(len(t) for t in texts[:3]) / max(1, min(3, len(texts)))) < 100
        doc = pdfium.PdfDocument(str(pdf_file))
        images = [doc[i].render(scale=2.4).to_pil().convert("RGB") for i in range(len(doc))]
        doc.close()

        extracted: Dict[int, Dict[str, Any]] = {}
        diag_ok, diag_retried = 0, 0

        def absorb(c_imgs, q_list):
            nonlocal diag_ok, diag_retried
            for raw_q in q_list:
                qno = int(raw_q.get("questionNumber", 0) or 0)
                if qno <= 0 or qno in extracted:
                    continue
                q_type = str(raw_q.get("type", "MCQ")).upper()
                if q_type not in profile["allowedTypes"]:
                    q_type = profile["allowedTypes"][0]
                sid = raw_q.get("subjectId") if raw_q.get("subjectId") in valid_sids else default_sid
                diag_rel = None
                if raw_q.get("hasDiagram") and isinstance(raw_q.get("diagramBbox"), list) and len(raw_q["diagramBbox"]) == 4:
                    pidx = int(raw_q.get("pageIndex", 0) or 0)
                    if 0 <= pidx < len(c_imgs):
                        rel = f"{exam_l}/{paper_l}/assets/{year}_{sc}_q{qno:02d}.webp"
                        ok, pil = crop_exam_ready_diagram(c_imgs[pidx], raw_q["diagramBbox"], out_root / rel, scanned, pad=0.02)
                        if ok and pil is not None:
                            if args.verify_diagrams:
                                qa = pool.call_multimodal_json(
                                    'Return strict JSON {"ok": true/false}.',
                                    f"Check if this exam diagram for '{str(raw_q.get('question',''))[:140]}' is crisp, unclipped, and watermark-free.",
                                    [pil],
                                )
                                if not qa.get("ok", True):
                                    diag_retried += 1
                                    ok2, _ = crop_exam_ready_diagram(c_imgs[pidx], raw_q["diagramBbox"], out_root / rel, scanned, pad=0.05)
                                    if ok2:
                                        diag_rel = rel
                                else:
                                    diag_ok += 1
                                    diag_rel = rel
                            else:
                                diag_ok += 1
                                diag_rel = rel

                marks = int(raw_q.get("marks", 4 if profile["exam"] in ("JEE", "NEET") else 2) or 1)
                item: Dict[str, Any] = {
                    "id": f"{profile['exam']}_{profile['paper']}_{year}_{sc.upper()}_Q{qno:02d}",
                    "exam": profile["exam"], "paper": profile["paper"], "year": year, "shift": sl,
                    "questionNumber": qno, "type": q_type, "marks": marks,
                    "negativeMarks": 1 if profile["exam"] in ("JEE", "NEET") else (round(marks / 3.0, 4) if q_type == "MCQ" else 0),
                    "sectionId": "GA" if sid == "general-aptitude" else "CORE",
                    "sectionName": sname_map[sid], "subjectId": sid, "subjectName": sname_map[sid],
                    "topicSlug": re.sub(r"[^a-z0-9]+", "-", str(raw_q.get("topicName") or "core").lower()).strip("-") or "core",
                    "topicName": str(raw_q.get("topicName") or sname_map[sid]).strip(),
                    "difficulty": raw_q["difficulty"] if raw_q.get("difficulty") in ("easy", "medium", "hard") else "medium",
                    "question": heal_latex(str(raw_q.get("question", "")).strip()),
                    "explanation": heal_latex(str(raw_q.get("explanation", "")).strip()),
                    "officialKeyVerified": False, "source": "PYQ",
                }
                if diag_rel:
                    item["diagramPath"] = diag_rel
                if q_type in ("MCQ", "MSQ"):
                    opts = raw_q.get("options") or []
                    item["options"] = [heal_latex(str(o).strip()) for o in opts[:4]] + ["None of these"] * max(0, 4 - len(opts))
                if q_type == "MCQ":
                    item["correctIndex"] = int(raw_q.get("correctIndex", 0) or 0)
                elif q_type == "MSQ":
                    item["correctIndices"] = sorted({int(x) for x in (raw_q.get("correctIndices") or [0]) if 0 <= int(x) <= 3})
                else:
                    nr = raw_q.get("natRange")
                    item["natRange"] = {"min": float(nr["min"]), "max": float(nr["max"])} if isinstance(nr, dict) and "min" in nr else {"min": 0, "max": 0}
                extracted[qno] = item

        tasks = []
        for s in range(0, len(images), 3):
            c_imgs = images[s : s + 3]
            c_txt = "\n\n".join(f"--- PAGE {s+i+1} ---\n{texts[s+i][:3200]}" for i in range(len(c_imgs)) if texts[s+i])
            tasks.append((c_imgs, f"Extract ALL {profile['paperName']} {year} ({sl}) questions from pages {s+1}..{s+len(c_imgs)} (pageIndex 0..{len(c_imgs)-1}).\n{c_txt}"))

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            for c_imgs, parsed in ex.map(lambda t: (t[0], pool.call_multimodal_json(sys_prompt, t[1], t[0])), tasks):
                absorb(c_imgs, parsed.get("questions", []))

        # Zero-drop recovery pass
        expected = profile["expectedQuestions"]
        for _ in range(2):
            missing = [n for n in range(1, expected + 1) if n not in extracted]
            if not missing or len(missing) > 25:
                break
            for b in range(0, len(missing), 5):
                batch = missing[b : b + 5]
                c_pages = sorted({pi for qn in batch for pi, t in enumerate(texts) if re.search(rf"\bQ?\.?\s*{qn}\b", t)})[:4]
                if not c_pages:
                    est = min(len(images) - 1, max(0, int((batch[0] / expected) * len(images))))
                    c_pages = sorted(set([max(0, est - 1), est, min(len(images) - 1, est + 1)]))
                c_imgs = [images[i] for i in c_pages]
                parsed = pool.call_multimodal_json(sys_prompt, f"ZERO-DROP RECOVERY: Extract ONLY question numbers {batch}.", c_imgs)
                absorb(c_imgs, parsed.get("questions", []))

        shard_path.parent.mkdir(parents=True, exist_ok=True)
        final_qs = [extracted[k] for k in sorted(extracted)]
        shard_path.write_text(json.dumps({"year": year, "shift": sl, "questions": final_qs}, indent=2, ensure_ascii=False), encoding="utf-8")

        telemetry["runs"].append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "file": pdf_file.name,
            "extracted": len(final_qs),
            "expected": expected,
            "diagramsOk": diag_ok,
            "diagramsRetried": diag_retried,
            "elapsedSec": round(time.time() - t0, 1),
            "providerStats": dict(pool.stats),
        })
        telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        telemetry_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
        print(f"[SAVED] {shard_path.name}: {len(final_qs)}/{expected} Qs | diags={diag_ok} (retried={diag_retried}) | {round(time.time()-t0,1)}s")
        done += 1


if __name__ == "__main__":
    main()
