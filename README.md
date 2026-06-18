# Better Than Busy — Career Intelligence Engine

> **This is not an AI agent. Yet.**
> It's a well-engineered automation pipeline disguised as AI.
> Follow this repo to watch it become one.

---

## What This Is

A Flask-based automation that:

1. Receives a career profile from a Tally form (webhook)
2. Extracts and cleans 7 structured fields
3. Sends the profile to Claude with a structured prompt
4. Generates a personalized Career Intelligence Report
5. Renders it as a formatted PDF
6. Emails it as an attachment via Resend

That's it. No memory. No planning. No tool use. No decisions.

**It's a pipeline — input in, output out.**

The goal of this repo is to document the journey from automation → agentic AI, in public, one commit at a time.

---

## Current Architecture

```
Tally Form
    ↓
Webhook (Flask)
    ↓
Field Extractor
    ↓
Claude Prompt (structured, static)
    ↓
PDF Generator (ReportLab)
    ↓
Email (Resend)
```

---

## Stack

| Layer | Tool |
|---|---|
| Form | Tally |
| Backend | Flask (Python) |
| Hosting | Replit |
| AI | Claude (Anthropic) |
| PDF | ReportLab |
| Email | Resend |

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/better-than-busy-engine
cd better-than-busy-engine
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set environment variables

```bash
ANTHROPIC_API_KEY=your_key
RESEND_API_KEY=your_key
```

On Replit: add these in **Secrets** (not in code).

### 4. Run

```bash
python app.py
```

### 5. Test webhook

```bash
curl -X POST http://localhost:8080/webhook \
  -H "Content-Type: application/json" \
  -d '{"data": {"responseId": "test001", "fields": []}}'
```

---

## Tally Form Fields

| Field Key | Maps To |
|---|---|
| question_x2deAr | name |
| question_BZX61A | about |
| question_k5ygAJ | current_role |
| question_JL6EZd | years_experience |
| question_v4AgBd | goal |
| question_KL6Ook | success_vision |
| question_LXbVGO | email |

---

## Roadmap

This repo follows a public build journey from automation to agentic AI.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the full plan.

| Phase | Status |
|---|---|
| Phase 1: Automation Pipeline | ✅ Done |
| Phase 2: Memory + Persistence | 🔜 Next |
| Phase 3: Multi-Agent System | 🔜 Planned |
| Phase 4: Tool Use + Real Data | 🔜 Planned |
| Phase 5: Paid Product | 🔜 Planned |

---

## Content Series

This repo is the foundation for the **Better Than Busy** content series.

Each phase is documented as:
- A LinkedIn post
- A short-form video (Reel)
- A YouTube build video

Follow the journey: [Better Than Busy](https://www.linkedin.com/in/YOUR_PROFILE)

---

## License

MIT
