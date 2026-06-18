import json
import os
import base64
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from anthropic import Anthropic
import resend
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

app = Flask(__name__)

# -----------------------------
# Clients
# -----------------------------
client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
resend.api_key = os.environ["RESEND_API_KEY"]

# -----------------------------
# Tally field mapping
# -----------------------------
FIELD_KEY_MAP = {
    "question_x2deAr": "name",
    "question_BZX61A": "about",
    "question_k5ygAJ": "current_role",
    "question_JL6EZd": "years_experience",
    "question_v4AgBd": "goal",
    "question_KL6Ook": "success_vision",
    "question_LXbVGO": "email",
}

SUBMISSIONS_FILE = "submissions.json"


# -----------------------------
# Field extraction
# -----------------------------
def resolve_value(field):
    value = field.get("value", "")
    options = field.get("options", [])
    if isinstance(value, list) and options:
        lookup = {opt["id"]: opt["text"] for opt in options}
        resolved = [lookup.get(v, v) for v in value]
        return resolved[0] if len(resolved) == 1 else resolved
    return value


def extract_fields(tally_payload):
    clean = {}
    fields = tally_payload.get("data", {}).get("fields", [])
    for field in fields:
        key = field.get("key", "")
        if key in FIELD_KEY_MAP:
            clean[FIELD_KEY_MAP[key]] = resolve_value(field)
    clean["submitted_at"] = (
        datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    )
    clean["response_id"] = tally_payload.get("data", {}).get("responseId", "unknown")
    return clean


def save_submission(clean_data):
    submissions = []
    if os.path.exists(SUBMISSIONS_FILE):
        with open(SUBMISSIONS_FILE, "r") as f:
            try:
                submissions = json.load(f)
            except json.JSONDecodeError:
                submissions = []
    submissions.append(clean_data)
    with open(SUBMISSIONS_FILE, "w") as f:
        json.dump(submissions, f, indent=2)


# -----------------------------
# PDF generation
# -----------------------------
def create_pdf(name, report_text):
    filename = f"/tmp/career_report_{name.replace(' ', '_')}.pdf"

    doc = SimpleDocTemplate(
        filename,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "BTBTitle",
        parent=styles["Title"],
        fontSize=22,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "BTBSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=colors.HexColor("#555555"),
        spaceAfter=4,
    )
    section_style = ParagraphStyle(
        "BTBSection",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1a1a2e"),
        spaceBefore=14,
        spaceAfter=4,
        borderPad=4,
    )
    body_style = ParagraphStyle(
        "BTBBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#2d2d2d"),
        spaceAfter=6,
    )

    story = []

    # Cover page
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("Better Than Busy", title_style))
    story.append(Paragraph("Career Intelligence Report", subtitle_style))
    story.append(
        HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1a1a2e"))
    )
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(f"Prepared for: <b>{name}</b>", subtitle_style))
    story.append(
        Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y')}", subtitle_style)
    )
    story.append(PageBreak())

    # Report body
    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue

        is_header = line.isupper() or (
            len(line) > 3 and line[0].isdigit() and line[1] in (".", ")")
        )

        if is_header:
            story.append(
                HRFlowable(
                    width="100%", thickness=0.5, color=colors.HexColor("#dddddd")
                )
            )
            story.append(Paragraph(line, section_style))
        else:
            line = line.replace("**", "<b>", 1).replace("**", "</b>", 1)
            story.append(Paragraph(line, body_style))

    doc.build(story)
    return filename


# -----------------------------
# Email with PDF attachment
# -----------------------------
def send_email_with_pdf(to_email, name, pdf_path):
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    encoded_pdf = base64.b64encode(pdf_bytes).decode("utf-8")

    params: resend.Emails.SendParams = {
        "from": "Better Than Busy <onboarding@resend.dev>",
        "to": [to_email],
        "subject": f"Your Career Intelligence Report, {name}",
        "html": f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
            <h2>Your Career Intelligence Report is Ready</h2>
            <p>Hi {name},</p>
            <p>Your personalized Better Than Busy Career Intelligence Report
            is attached to this email.</p>
            <p>This report includes:</p>
            <ul>
                <li>Current Position Analysis</li>
                <li>AI Impact Assessment</li>
                <li>Future Skills Intelligence</li>
                <li>Career Opportunity Map</li>
                <li>90-Day Learning Blueprint</li>
                <li>30-Day Action Plan</li>
            </ul>
            <p>Better Than Busy</p>
        </div>
        """,
        "attachments": [
            {
                "filename": f"Career_Intelligence_Report_{name}.pdf",
                "content": list(pdf_bytes),
            }
        ],
    }

    resend.Emails.send(params)
    print("EMAIL SENT SUCCESSFULLY")


# -----------------------------
# Routes
# -----------------------------
@app.route("/", methods=["GET"])
def index():
    return "Better Than Busy Engine Running"


@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        raw = request.get_json(force=True, silent=True)

        print("=== Raw Tally Payload ===")
        print(json.dumps(raw, indent=2))

        clean = extract_fields(raw)

        print("=== Extracted Profile ===")
        print(json.dumps(clean, indent=2))

        save_submission(clean)

        # -----------------------------
        # Claude prompt
        # -----------------------------
        prompt = f"""
You are an elite Career Intelligence Strategist working for Better Than Busy.
Generate a personalized Career Intelligence Report. Be structured, concise, analytical and actionable.
No motivational language. No fluff. No generic advice. Evidence-based only.

INPUT PROFILE
Name: {clean.get("name")}
About: {clean.get("about")}
Current Role: {clean.get("current_role")}
Experience: {clean.get("years_experience")}
Goal: {clean.get("goal")}
Vision: {clean.get("success_vision")}

OUTPUT STRUCTURE (use these exact section headers in ALL CAPS)

EXECUTIVE SUMMARY
- Current position, key opportunities, risks, direction

CURRENT POSITION ANALYSIS
- Strengths, competitive advantages, transferable skills, market positioning

HIDDEN CONSTRAINTS
- Skill gaps, positioning issues, visibility gaps, leadership gaps, AI adoption gaps

AI IMPACT (3-5 YEARS)
- What AI will automate, augment, and what remains highly human

FUTURE SKILLS (TOP 5)
- For each: why it matters, market demand, learning priority

CAREER OPPORTUNITY MAP
- Path 1: Safe Path
- Path 2: Growth Path
- Path 3: High Leverage Path
- For each include: Income Potential, AI Resilience Score (1-10), Difficulty (1-10), Why it fits

AI LEVERAGE OPPORTUNITIES
- 3 specific systems, workflows or agents they should build

90-DAY LEARNING BLUEPRINT
- Month 1, Month 2, Month 3 with skills, resources, projects

30-DAY ACTION PLAN
- Week 1, Week 2, Week 3, Week 4

BETTER THAN BUSY INTELLIGENCE INSIGHT
- One contrarian insight specific to this person
"""

        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )

        report = ""
        for block in response.content:
            if getattr(block, "type", None) == "text":
                text = getattr(block, "text", "")
                report += text

        print("=== REPORT GENERATED ===")
        print(report)

        # PDF → Email
        pdf_path = create_pdf(clean.get("name", "User"), report)
        print(f"PDF created: {pdf_path}")

        send_email_with_pdf(clean.get("email"), clean.get("name"), pdf_path)

        if os.path.exists(pdf_path):
            os.remove(pdf_path)

        return jsonify({"success": True})

    except Exception as e:
        print(f"Error processing webhook: {e}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/submissions", methods=["GET"])
def submissions():
    if not os.path.exists(SUBMISSIONS_FILE):
        return jsonify([])
    with open(SUBMISSIONS_FILE, "r") as f:
        data = json.load(f)
    return jsonify(data)


# -----------------------------
# App Start
# -----------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
