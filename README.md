# SAMVIT — Explainable & Multilingual AI Framework for Citizen Welfare Discovery & Document Verification

> **Tagline**: *"Right Scheme. Verified Documents. Transparent Guidance in Every Citizen's Language."*  
> **Research Showcase**: *Aavishkar 2026 Research Convention (Zonal Round Selection)*

---

## Overview

**SAMVIT** is an explainable, privacy-first, and multilingual AI welfare platform built to bridge the last-mile gap between citizens and government schemes. It combines deterministic eligibility matching across **50 verified Central and State welfare schemes**, a **9-language AI conversational assistant**, and an **automated cross-document OCR verification pipeline** that checks citizen documents before portal submission—with zero server-side document retention.

### Key Features
1. **Verified Welfare Scheme Discovery Engine**: Rule-based eligibility matching across **50 Central and State schemes** spanning 9 sectors (Education, Agriculture, Healthcare, Women & Child Welfare, Housing, MSME/Livelihood, Social Security, Skill Development, and Financial Inclusion) with State/Central level filters and direct redirection to official government application portals.
2. **Multilingual AI Welfare Assistant (9 Indian Languages)**: Interactive voice-and-text chatbot powered by Groq (`llama-3.3-70b-versatile` and `llama-3.1-8b-instant`) with native UI and conversational support across **English, Hindi, Marathi, Gujarati, Bengali, Tamil, Telugu, Kannada, and Punjabi**.
3. **Cross-Document OCR & Consistency Verification**: Hybrid extraction pipeline using **Tesseract OCR**, **PyMuPDF (`fitz`)**, **Pillow**, and structured LLM JSON verification (`ai/document_ai.py`) to validate Aadhaar, PAN, Income Certificates, Caste Certificates, and Academic Marksheets against applicant profiles—flagging name, DOB, address/PIN, and category mismatches before submission.
4. **Privacy-by-Design & Zero-Retention Architecture**: Uploaded citizen documents are processed transiently in memory/temporary buffers and automatically purged immediately after verification, with pre-LLM masking of sensitive Aadhaar and PAN identifiers.
5. **Explainable Eligibility & Application Guidance**: Transparent pass/fail eligibility breakdowns, required document checklists, grievance/help desk guidance, and application readiness tracking without opaque black-box rejections.

---

## Disclaimer

> **Informational Recommendation Disclaimer**:  
> *"SAMVIT provides informational scheme recommendations and pre-submission document verification. Final eligibility, verification, and benefit approval are determined solely by the respective government department or official portal."*

---

## Architecture & Database Schema

```text
[ Frontend: HTML5, CSS3, Bootstrap 5, Jinja2, Multilingual JS ]
                              │
                              ▼
             [ Python Flask Application (app.py) ]
              ├── Scheme Discovery & Eligibility Engine
              ├── Multilingual AI Assistant (Groq API)
              ├── Cross-Document OCR Pipeline (Tesseract + PyMuPDF + LLM)
              └── Zero-Retention Privacy & PII Masking Layer
                              │
                              ▼
             [ SQLite Database (database/samvit.db) ]
