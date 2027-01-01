#!/usr/bin/env python3
"""
LearnWithEase v5.0 — Rebuilds JEE Main Subject Shards, `jee/main/manifest.json`
(2002–2026 · 111 Ready-Made JEE Main 2027 Tests), and `jee/main/pattern_2027.json`
(self-learning rolling pattern from 2019–2026, auto-including 2026+ whenever added!).
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JEE_SUBJECTS = [
    ("jee-physics", "Physics (JEE)"),
    ("jee-chemistry", "Chemistry (JEE)"),
    ("jee-mathematics", "Mathematics (JEE)"),
]

FULL_MOCK_TIERS = [
    ("Foundation Series", 1, 5, "Balanced 2002–2026 pool strictly filtered to NTA JEE Main 2027 54-unit syllabus (75 Qs · 300M · +4/−1)."),
    ("Session 1 (Jan) Target", 6, 10, "Calibrated to January NTA shift pacing: 20 MCQ + 5 Compulsory Numericals per subject."),
    ("Session 2 (Apr) Target", 11, 15, "Calibrated to April NTA shift rigor with multi-concept numerical problem sets."),
    ("2019–2026 High-Yield", 16, 20, "Concentrated on recent NTA CBT shifts (2019–2026) matching modern framing."),
    ("99+ Percentile Ranker", 21, 25, "High-difficulty conceptual & calculation tests designed to push past 200+/300."),
    ("Grand Final 2027 Series", 26, 30, "Full-dress NTA JEE Main 2027 final simulations (75 Compulsory Qs · 300 Marks · 180 Mins)."),
    ("2026 Pattern Mirror Series", 31, 36, "Built directly from the latest 2026 NTA Jan & Apr shift trends (75 Compulsory Qs · 300 Marks · +4/−1 · 2027 Syllabus)."),
]

UNIT_COMBO_SERIES = [
    # Physics (10)
    ("jee-unit-phy-mech-1", "Physics Unit Test: Mechanics & Rotational #1", "jee-physics", 25, 60, 701001),
    ("jee-unit-phy-mech-2", "Physics Unit Test: Mechanics & Rotational #2", "jee-physics", 25, 60, 701002),
    ("jee-unit-phy-thermo-1", "Physics Unit Test: Thermodynamics, KTG & Waves #1", "jee-physics", 25, 60, 701003),
    ("jee-unit-phy-thermo-2", "Physics Unit Test: Thermodynamics, KTG & Waves #2", "jee-physics", 25, 60, 701004),
    ("jee-unit-phy-elec-1", "Physics Unit Test: Electrostatics & Current Electricity #1", "jee-physics", 25, 60, 701005),
    ("jee-unit-phy-elec-2", "Physics Unit Test: Electrostatics & Current Electricity #2", "jee-physics", 25, 60, 701006),
    ("jee-unit-phy-mag-1", "Physics Unit Test: Magnetism, EMI & AC #1", "jee-physics", 25, 60, 701007),
    ("jee-unit-phy-mag-2", "Physics Unit Test: Magnetism, EMI & AC #2", "jee-physics", 25, 60, 701008),
    ("jee-unit-phy-mod-1", "Physics Unit Test: Optics, Modern Physics & Semiconductors #1", "jee-physics", 25, 60, 701009),
    ("jee-unit-phy-mod-2", "Physics Unit Test: Optics, Modern Physics & Semiconductors #2", "jee-physics", 25, 60, 701010),
    # Chemistry (10)
    ("jee-unit-chem-phys-1", "Chemistry Unit Test: Physical Chemistry (Thermo, Eq, Kinetics) #1", "jee-chemistry", 25, 60, 702001),
    ("jee-unit-chem-phys-2", "Chemistry Unit Test: Physical Chemistry (Solutions, Electrochem) #2", "jee-chemistry", 25, 60, 702002),
    ("jee-unit-chem-phys-3", "Chemistry Unit Test: Atomic Structure & Bonding #3", "jee-chemistry", 25, 60, 702003),
    ("jee-unit-chem-inorg-1", "Chemistry Unit Test: Coordination & d/f-Block #1", "jee-chemistry", 25, 60, 702004),
    ("jee-unit-chem-inorg-2", "Chemistry Unit Test: Periodicity & Trimmed p-Block #2", "jee-chemistry", 25, 60, 702005),
    ("jee-unit-chem-org-1", "Chemistry Unit Test: GOC, Isomerism & Hydrocarbons #1", "jee-chemistry", 25, 60, 702006),
    ("jee-unit-chem-org-2", "Chemistry Unit Test: Haloalkanes, Alcohols & Phenols #2", "jee-chemistry", 25, 60, 702007),
    ("jee-unit-chem-org-3", "Chemistry Unit Test: Aldehydes, Ketones & Carboxylic Acids #3", "jee-chemistry", 25, 60, 702008),
    ("jee-unit-chem-org-4", "Chemistry Unit Test: Amines & Biomolecules #4", "jee-chemistry", 25, 60, 702009),
    ("jee-unit-chem-mixed-5", "Chemistry Unit Test: High-Yield Numerical Drill #5", "jee-chemistry", 25, 60, 702010),
    # Mathematics (10)
    ("jee-unit-math-alg-1", "Maths Unit Test: Quadratics, Complex & Sequences #1", "jee-mathematics", 25, 60, 703001),
    ("jee-unit-math-alg-2", "Maths Unit Test: Matrices, Determinants & P&C #2", "jee-mathematics", 25, 60, 703002),
    ("jee-unit-math-alg-3", "Maths Unit Test: Binomial, Probability & Statistics #3", "jee-mathematics", 25, 60, 703003),
    ("jee-unit-math-calc-1", "Maths Unit Test: Functions, Limits & Continuity #1", "jee-mathematics", 25, 60, 703004),
    ("jee-unit-math-calc-2", "Maths Unit Test: Differentiation & AOD #2", "jee-mathematics", 25, 60, 703005),
    ("jee-unit-math-calc-3", "Maths Unit Test: Indefinite & Definite Integration #3", "jee-mathematics", 25, 60, 703006),
    ("jee-unit-math-calc-4", "Maths Unit Test: Area Under Curves & Differential Eq #4", "jee-mathematics", 25, 60, 703007),
    ("jee-unit-math-coord-1", "Maths Unit Test: Straight Lines & Circles #1", "jee-mathematics", 25, 60, 703008),
    ("jee-unit-math-coord-2", "Maths Unit Test: Conic Sections (2027 Syllabus) #2", "jee-mathematics", 25, 60, 703009),
    ("jee-unit-math-vec3d-1", "Maths Unit Test: Vectors & 3D Lines (No Planes) #1", "jee-mathematics", 25, 60, 703010),
]


def main():
    years_dir = ROOT / "jee/main/shards/years"
    subjects_dir = ROOT / "jee/main/shards/subjects"
    years_dir.mkdir(parents=True, exist_ok=True)
    subjects_dir.mkdir(parents=True, exist_ok=True)

    all_qs = []
    parsed_stats = {}
    for f in sorted(years_dir.glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        qs = data.get("questions", []) if isinstance(data, dict) else data
        all_qs.extend(qs)
        elig = sum(1 for q in qs if q.get("jee2027InSyllabus", q.get("gate2027InSyllabus", True)) is not False)
        parsed_stats[f.stem.lower()] = {"count": len(qs), "eligible": elig}

    unique_qs = list({q["id"]: q for q in all_qs}.values())
    all_yrs = [int(q.get("year", 2025)) for q in unique_qs]
    min_yr = min(2002, min(all_yrs)) if all_yrs else 2002
    max_yr = max(2026, max(all_yrs)) if all_yrs else 2026

    subjects_meta = []
    for sid, sname in JEE_SUBJECTS:
        sq = sorted([q for q in unique_qs if q.get("subjectId") == sid], key=lambda x: (-int(x.get("year", 0)), int(x.get("questionNumber", 0))))
        rel = f"jee/main/shards/subjects/{sid}.json"
        (ROOT / rel).write_text(json.dumps({"subjectId": sid, "subjectName": sname, "questions": sq}, indent=2, ensure_ascii=False), encoding="utf-8")
        yrs = [int(q["year"]) for q in sq] or [min_yr, max_yr]
        elig_c = sum(1 for q in sq if q.get("jee2027InSyllabus", q.get("gate2027InSyllabus", True)) is not False)
        subjects_meta.append({
            "subjectId": sid,
            "subjectName": sname,
            "shardPath": rel,
            "questionCount": len(sq),
            "gate2027EligibleCount": elig_c,
            "yearSpan": [min(yrs), max(yrs)],
        })

    # Build year/shift catalog from catalog_source.json + disk scan
    catalog_file = ROOT / "jee/main/catalog_source.json"
    cat_entries = json.loads(catalog_file.read_text(encoding="utf-8")).get("papers", []) if catalog_file.exists() else []
    years_list = []
    total_pdfs = 0

    for p in sorted(cat_entries, key=lambda x: (-int(x.get("year", 0)), x.get("id", ""))):
        pid = p["id"]
        yr = int(p["year"])
        qp_rel = f"jee/main/pdfs/questions/{pid}_QP.pdf"
        key_rel = f"jee/main/pdfs/keys/{pid}_Key.pdf"
        shard_rel = f"jee/main/shards/years/{pid}.json"
        has_pdf = (ROOT / qp_rel).exists()
        if has_pdf:
            total_pdfs += 1
        st = parsed_stats.get(pid.lower(), {"count": 0, "eligible": 0})
        years_list.append({
            "id": pid,
            "year": yr,
            "shift": p.get("shift") or p.get("dateLabel") or "Single Shift",
            "title": p.get("title") or f"JEE Main {yr}",
            "organizingInstitute": "NTA" if yr >= 2019 else "CBSE (AIEEE)" if yr <= 2012 else "CBSE",
            "pdfPath": qp_rel,
            "answerKeyPdfPath": key_rel if (ROOT / key_rel).exists() else None,
            "shardPath": shard_rel,
            "questionCount": st["count"] if st["count"] > 0 else (75 if yr == 2020 or yr >= 2025 else 90),
            "gate2027EligibleCount": st["eligible"],
            "pdfSizeKb": round((ROOT / qp_rel).stat().st_size / 1024) if has_pdf else None,
            "hasPdf": has_pdf,
            "hasParsedQuestions": st["count"] > 0,
        })

    # 30 Full-Length Mocks + 45 Subject Sets + 30 Unit Combos = 111 Ready-Made Tests!
    ready_full = []
    for tier, s_n, e_n, desc in FULL_MOCK_TIERS:
        for i in range(s_n, e_n + 1):
            ready_full.append({
                "id": f"jee-main-2027-mock-{i:02d}",
                "title": f"JEE Main 2027 Full Mock #{i:02d} — {tier}",
                "description": desc,
                "seriesTier": tier,
                "kind": "FULL_EXAM",
                "questionCount": 75,
                "totalMarks": 300,
                "durationMinutes": 180,
                "seed": 502700 + i,
                "yearRangeLabel": f"{min_yr}–{max_yr} · Strict JEE 2027 Syllabus",
            })

    ready_subj = []
    for sidx, (sid, sname) in enumerate(JEE_SUBJECTS):
        for set_no in range(1, 16):  # 15 sets x 3 subjects = 45 subject sets!
            ready_subj.append({
                "id": f"jee-subj-{sid}-set-{set_no:02d}",
                "title": f"{sname} — JEE 2027 Set #{set_no:02d}",
                "description": f"25 compulsory {sname} questions (20 MCQ + 5 Numerical · 100 Marks · 60 Mins · +4/−1) following NTA 2027 norms.",
                "seriesTier": f"Set {set_no} of 15",
                "kind": "SUBJECT_TEST",
                "subjectId": sid,
                "subjectName": sname,
                "questionCount": 25,
                "totalMarks": 100,
                "durationMinutes": 60,
                "seed": 602700 + sidx * 100 + set_no,
                "yearRangeLabel": f"{min_yr}–{max_yr} · JEE 2027 Norms",
            })

    ready_combos = [
        {
            "id": cid,
            "title": title,
            "description": "25-question focused JEE Main 2027 unit test (20 MCQ + 5 Numerical · 100 Marks · +4/−1).",
            "seriesTier": "Unit Focus",
            "kind": "COMBO_SECTIONAL",
            "subjectId": sid,
            "subjectIds": [sid],
            "subjectName": title,
            "questionCount": qcnt,
            "totalMarks": qcnt * 4,
            "durationMinutes": dur,
            "seed": seed,
            "yearRangeLabel": f"{min_yr}–{max_yr} · 2027 Syllabus",
        }
        for cid, title, sid, qcnt, dur, seed in UNIT_COMBO_SERIES
    ]

    total_elig = sum(1 for q in unique_qs if q.get("jee2027InSyllabus", q.get("gate2027InSyllabus", True)) is not False)
    manifest = {
        "schemaVersion": 4,
        "exam": "JEE",
        "paper": "MAIN",
        "paperName": "JEE Main (Paper 1 — B.E./B.Tech)",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "totalQuestions": len(unique_qs),
        "totalGate2027Eligible": total_elig,
        "totalPdfs": total_pdfs,
        "yearRange": [min_yr, max_yr],
        "years": years_list,
        "subjects": subjects_meta,
        "readyMadeFullMocks": ready_full,
        "readyMadeSubjectSets": ready_subj,
        "readyMadeComboSeries": ready_combos,
    }
    (ROOT / "jee/main/manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Self-learning empirical pattern JSON (2019–2026, automatically grows to 2026+ when added!)
    modern = [q for q in unique_qs if int(q.get("year", 0)) >= 2019 and q.get("jee2027InSyllabus", True) is not False]
    shifts = sorted({f"{q['year']}_{q.get('shift', 's1')}" for q in modern})
    pattern_doc = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "windowYears": [2019, max(2026, max_yr)],
        "shiftCount": len(shifts),
        "sampleQuestions": len(modern),
        "typeCounts": {t: sum(1 for q in modern if q.get("type") == t) for t in ("MCQ", "NAT")},
        "subjectCounts": {sid: sum(1 for q in modern if q.get("subjectId") == sid) for sid, _ in JEE_SUBJECTS},
    }
    (ROOT / "jee/main/pattern_2027.json").write_text(json.dumps(pattern_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[OK] Rebuilt jee/main/manifest.json ({min_yr}–{max_yr} · {len(years_list)} shifts · "
        f"111 Ready-Made Tests): {len(unique_qs)} Qs ({total_elig} 2027-eligible), {total_pdfs} PDFs."
    )


if __name__ == "__main__":
    main()
