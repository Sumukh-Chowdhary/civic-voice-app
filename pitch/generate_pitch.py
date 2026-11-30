"""Generate the text-rich CivicVoice pitch deck PDF using ReportLab."""

import os
from reportlab.lib.pagesizes import landscape, LETTER
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CivicVoice_Pitch_Deck.pdf")


def build_styles():
    base = getSampleStyleSheet()
    styles = {
        "kicker": ParagraphStyle(
            "Kicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=colors.HexColor("#2563EB"),
            spaceAfter=6,
        ),
        "title": ParagraphStyle(
            "SlideTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=28,
            textColor=colors.HexColor("#0F172A"),
            alignment=0,
            spaceAfter=10,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=13,
            leading=18,
            textColor=colors.HexColor("#475569"),
            spaceAfter=14,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1E3A8A"),
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=16,
            leftIndent=16,
            firstLineIndent=-10,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=5,
        ),
    }
    return styles


def bullet(text: str, styles: dict) -> Paragraph:
    return Paragraph(f"• {text}", styles["bullet"])


def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(0.75 * inch, 0.4 * inch, "CivicVoice — Voice-First Multilingual Civic Grievance Platform")
    canvas.drawRightString(10.25 * inch, 0.4 * inch, f"Slide {doc.page}")
    canvas.restoreState()


def generate_pdf():
    doc = SimpleDocTemplate(
        OUTPUT_PATH,
        pagesize=landscape(LETTER),
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="CivicVoice Pitch Deck",
        author="CivicVoice Team",
    )
    s = build_styles()
    story = []

    # Slide 1: Cover
    story.append(Spacer(1, 0.9 * inch))
    story.append(Paragraph("CIVICVOICE  |  PUBLIC INFRASTRUCTURE & CIVIC SERVICES", s["kicker"]))
    story.append(Paragraph("CivicVoice: Voice-First Civic Grievance Reporting", s["title"]))
    story.append(
        Paragraph(
            "Empowering citizens to report everyday civic problems simply by speaking in Telugu, Hindi, English, or code-mixed speech (Tenglish / Hinglish) — with guided voice follow-ups, read-aloud confirmation, and instant ticket tracking.",
            s["subtitle"],
        )
    )
    story.append(Spacer(1, 0.2 * inch))
    summary_table = Table(
        [
            ["Core Flow", "Speak Problem -> Auto-Identify Issue -> Guided Follow-Up (Location / Duration) -> Read-Aloud Confirm -> Ticket ID"],
            ["Languages", "Telugu, Hindi, English, and Code-Mixed Speech (Tenglish / Hinglish)"],
            ["Architecture", "Vue 3 Frontend (:5173) + Flask Backend & SQLite (:5000) + Python Voice Service (:5001) via Docker Compose"],
        ],
        colWidths=[1.6 * inch, 7.9 * inch],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6FF")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1E3A8A")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(summary_table)
    story.append(PageBreak())

    # Slide 2: Problem & Solution
    story.append(Paragraph("01  |  PROBLEM AND SOLUTION", s["kicker"]))
    story.append(Paragraph("Breaking the Language & Form Barrier in Civic Reporting", s["title"]))
    story.append(Paragraph("Who Has the Problem", s["h2"]))
    story.append(
        bullet(
            "<b>Everyday urban and semi-urban citizens in India</b> — especially elderly residents, daily-wage workers, and non-English speakers — face recurring civic issues: uncollected garbage, blocked drainage, damaged roads/potholes, broken streetlights, and water supply disruptions.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Existing municipal portals fail them</b> because they require typing in English, navigating multi-screen dropdowns, and guessing which municipal department owns the issue.",
            s,
        )
    )
    story.append(Paragraph("How CivicVoice Solves It", s["h2"]))
    story.append(
        bullet(
            "<b>Speak Naturally in Any Preferred Language:</b> Citizens tap one microphone button and speak in Telugu, Hindi, English, or Tenglish/Hinglish (e.g., <i>'There has been garbage near our house for four days and nobody has collected it'</i>).",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Automatic Issue & Slot Extraction:</b> CivicVoice converts speech to text, classifies the complaint (e.g., Garbage Collection -> Sanitation Department), and extracts duration, location, and urgency.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Guided One-Question-at-a-Time Voice Flow:</b> If details are missing, the system asks aloud one step at a time (Issue -> Location -> Duration -> Details), reads back the summary for confirmation, and generates a trackable ticket ID (e.g., CV-2026-XXXX).",
            s,
        )
    )
    story.append(PageBreak())

    # Slide 3: Who It Is For
    story.append(Paragraph("02  |  WHO IT IS FOR", s["kicker"]))
    story.append(Paragraph("Target Users and Market Opportunity", s["title"]))
    story.append(Paragraph("Primary & Secondary User Groups", s["h2"]))
    story.append(
        bullet(
            "<b>Citizens (Primary Reporters):</b> Smartphone users in Indian cities and towns who prefer speaking in their regional language rather than typing long forms, including senior citizens and low-literacy or vernacular-first users.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Resident Welfare Associations (RWAs) & Community Volunteers:</b> Neighborhood coordinators who log and track shared street-level complaints on behalf of residents.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Municipal Grievance Cells & Field Departments:</b> Sanitation, Drainage, Roads (PWD), Streetlighting, and Water Works teams that receive structured, pre-routed tickets instead of unstructured phone calls.",
            s,
        )
    )
    story.append(Paragraph("How Many Users Could There Be?", s["h2"]))
    story.append(
        bullet(
            "<b>Addressable Population in India:</b> 400M+ urban residents across 4,000+ cities and towns; 80M+ Telugu speakers and 500M+ Hindi speakers who benefit directly from native voice reporting.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Initial Pilot Footprint:</b> A single municipal ward or RWA cluster covers 10,000 to 50,000 residents (~2,000 to 10,000 households). Scaling to one metro municipal corporation reaches 1M to 10M+ citizens.",
            s,
        )
    )
    story.append(PageBreak())

    # Slide 4: What It Depends On
    story.append(Paragraph("03  |  WHAT IT DEPENDS ON", s["kicker"]))
    story.append(Paragraph("Voice Tools, AI Models, and Cost/Outage Resilience", s["title"]))
    deps_table = Table(
        [
            ["Layer", "Primary Dependency", "If It Gets Costly or Stops Working (Fallback Plan)"],
            [
                "Speech-to-Text\n(STT)",
                "Browser Web Speech API (te-IN, hi-IN, en-IN) with pause-tolerant auto-reconnect; optional Gemini multimodal audio.",
                "Works at $0 cost via browser SpeechRecognition; manual text input & direct form mode remain available if mic/API is unavailable.",
            ],
            [
                "NLU & Slot\nExtraction",
                "Google Gemini (gemini-2.5-flash) via google-genai with multi-key rotation (up to 5 keys + cooldown).",
                "Automatically falls back to our built-in offline rule-based multilingual NLU engine (nlu.py) with $0 API cost and zero crashes.",
            ],
            [
                "Text-to-Speech\n(TTS)",
                "edge-tts neural voices (te-IN-ShrutiNeural, hi-IN-SwaraNeural, en-IN-NeerjaNeural).",
                "Frontend automatically falls back to browser window.speechSynthesis so prompts still read aloud offline/without edge-tts.",
            ],
            [
                "Backend & Data",
                "Python Flask APIs + local SQLite (civic.db) + Docker Compose.",
                "Self-hosted in Docker with persistent volume; zero external cloud database lock-in; portable to PostgreSQL later.",
            ],
        ],
        colWidths=[1.35 * inch, 3.85 * inch, 4.3 * inch],
    )
    deps_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("LEADING", (0, 0), (-1, -1), 14),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(deps_table)
    story.append(Spacer(1, 0.15 * inch))
    story.append(
        Paragraph(
            "<b>Key Takeaway:</b> CivicVoice starts and runs end-to-end with zero paid API keys. External AI models enhance accuracy, while local rule-based NLU and browser speech APIs guarantee continuity.",
            s["body"],
        )
    )
    story.append(PageBreak())

    # Slide 5: Launch Plan
    story.append(Paragraph("04  |  LAUNCH PLAN", s["kicker"]))
    story.append(Paragraph("How We Will Reach Our First Users and Grow", s["title"]))
    story.append(Paragraph("Phase 1: Hyperlocal Ward & RWA Pilot (Weeks 1–4)", s["h2"]))
    story.append(
        bullet(
            "<b>Zero-Install Access via QR Codes:</b> Place weatherproof QR posters at apartment notice boards, municipal ward offices, and public waste-collection points. Citizens scan and speak a complaint in 30 seconds on any mobile browser.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Target First 500–1,000 Users:</b> Partner with 2 Resident Welfare Associations and local civic volunteers to log real garbage, drainage, and streetlight tickets and measure resolution turnaround.",
            s,
        )
    )
    story.append(Paragraph("Phase 2: Municipal Integration & Channel Expansion (Months 2–4)", s["h2"]))
    story.append(
        bullet(
            "<b>Department Workflow Dashboards:</b> Give ward officers a simple status-update view (Open -> In Progress -> Resolved) so citizens receive real progress updates by voice.",
            s,
        )
    )
    story.append(
        bullet(
            "<b>Low-Connectivity Channels:</b> Add WhatsApp voice-note forwarding and toll-free IVR call-in for feature-phone users, plus Tamil, Kannada, and Marathi language packs.",
            s,
        )
    )
    story.append(Paragraph("Phase 3: City-Wide Scale & Sustainability (Months 5+)", s["h2"]))
    story.append(
        bullet(
            "<b>B2G Municipal Licensing:</b> Offer turnkey deployments to municipal corporations and Smart City missions, paired with ward-level hotspot analytics (identifying recurring drainage, road, and waste bottlenecks).",
            s,
        )
    )

    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    print(f"Generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_pdf()
