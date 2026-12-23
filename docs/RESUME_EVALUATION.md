# TalentOrbit — Resume Extraction Evaluation

This document separates **deterministic post-processing tests**, **mocked LLM tests**, and **live Groq evaluation**.

## Synthetic Reference Metric Formulas
- `Precision = TP / (TP + FP)` (0.0 when denominator is 0)
- `Recall = TP / (TP + FN)` (0.0 when denominator is 0)
- `F1 = 2 * Precision * Recall / (Precision + Recall)` (0.0 when denominator is 0)

## Observed Live Groq Structured Extraction (Synthetic Asha Example Fixture)
- **Model:** `openai/gpt-oss-120b`
- **Latency:** `3728 ms`
- **Tokens:** `2244` prompt / `2234` completion / `4478` total
- **Expected Skills (10):** `Python`, `SQL`, `C++`, `C#`, `React.js`, `Node.js`, `FastAPI`, `PostgreSQL`, `Docker`, `Machine Learning`
- **Extracted:** `10 / 10` (`TP=10`, `FP=0`, `FN=0`, Precision `1.00`, Recall `1.00`, F1 `1.00` on this single synthetic fixture).
- **Note:** A single synthetic fixture does **not** prove generalization or permanent elimination of intermittent upstream errors.

## Deterministic Hybrid Extraction Verification (`test_phase5_1_refinement.py`)
- Verifies project/internship technologies (`Node.js`, `Express.js`, `Supabase`, `REST APIs`, `MongoDB`, `JWT`, `Docker`) merge into the primary skills list with multiple evidence sources and zero extra LLM calls.
- Verifies `NPTEL Elite Certification` reclassification and education abbreviation equivalence (`BTech` ↔ `Bachelor of Technology`, `IT` ↔ `Information Technology`, `MLRIT` ↔ `MLR Institute of Technology`).
