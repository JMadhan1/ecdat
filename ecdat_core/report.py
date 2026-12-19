"""Stage 4 (report) - one-page PDF summary via ReportLab.

The "harvest now, decrypt later" callout is front and centre, followed by the
band counts, overall posture, and the top RED findings with their PQC fixes.
Falls back to print-optimised HTML (see app.py) if ReportLab is unavailable.
"""
from __future__ import annotations

import datetime
import io

from .pipeline import run_scan

# Band -> (fill, text) colours as hex strings; resolved to ReportLab colors lazily.
_BAND_FILL = {"red": "#dc2626", "amber": "#f59e0b", "green": "#059669"}


def reportlab_available() -> bool:
    try:
        import reportlab  # noqa: F401
        return True
    except Exception:
        return False


def build_report_pdf(path: str, limits: dict | None = None, target_label: str | None = None) -> bytes:
    """Render a one-page PDF for the repo at `path`. Returns raw PDF bytes."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    result = run_scan(path, limits=limits, target_label=target_label)
    s = result["summary"]
    findings = result["findings"]
    generated = result["generated"][:19].replace("T", " ")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=LETTER,
        leftMargin=0.7 * inch, rightMargin=0.7 * inch,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        title=f"ECDAT Quantum-Readiness Report - {result['target']}",
        author="ECDAT (CH-44)",
    )
    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=20, leading=23, spaceAfter=2, alignment=TA_LEFT)
    SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"))
    H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12, leading=15,
                        textColor=colors.HexColor("#0f172a"), spaceBefore=12, spaceAfter=4)
    BODY = ParagraphStyle("BODY", parent=ss["Normal"], fontSize=9.5, leading=13)
    CELL = ParagraphStyle("CELL", parent=ss["Normal"], fontSize=8.5, leading=11)
    CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")
    WHITE = ParagraphStyle("WHITE", parent=BODY, textColor=colors.white, fontSize=10, leading=14)
    WHITEB = ParagraphStyle("WHITEB", parent=WHITE, fontName="Helvetica-Bold", fontSize=11)

    story = []

    # --- header ---
    story.append(Paragraph("ECDAT - Quantum-Readiness Report", H1))
    story.append(Paragraph(
        f"Enterprise Cryptographic Discovery &amp; Post-Quantum Readiness Analyzer &nbsp;·&nbsp; "
        f"Target: <b>{result['target']}</b> &nbsp;·&nbsp; Scanned {generated} UTC &nbsp;·&nbsp; CH-44",
        SUB))
    story.append(Spacer(1, 10))

    # --- harvest-now, decrypt-later callout (front and centre) ---
    exposed = [f for f in findings if f.get("mosca", {}).get("exposed")]
    callout_rows = [[Paragraph("HARVEST NOW &middot; DECRYPT LATER", WHITEB)]]
    if exposed:
        top = exposed[0]
        callout_rows.append([Paragraph(
            f"{s['quantum_exposed']} finding(s) are already exposed: data shelf-life + migration time "
            f"exceeds the estimated quantum-computer arrival (X + Y &gt; Z). Adversaries can capture this "
            f"ciphertext today and decrypt it once a cryptographically-relevant quantum computer exists.",
            WHITE)])
        callout_rows.append([Paragraph(
            f"Top exposure: <b>{top['display']}</b> at <b>{top['location']}</b> protects "
            f"{top['data_lifetime_years']}-year data &rarr; migrate to <b>{top['recommendation']}</b>.",
            WHITE)])
    else:
        callout_rows.append([Paragraph(
            "No harvest-now-decrypt-later exposure detected in this scan. Continue migrating "
            "quantum-vulnerable algorithms before the estimated CRQC arrival.", WHITE)])
    callout = Table(callout_rows, colWidths=[doc.width])
    callout.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#dc2626")),
        ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, 0), 9), ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
        ("TOPPADDING", (0, 1), (-1, -1), 2),
    ]))
    story.append(callout)
    story.append(Spacer(1, 12))

    # --- posture + band counts ---
    story.append(Paragraph("Posture", H2))
    overall = s["overall"]
    posture = Table(
        [[Paragraph(f"<b>{overall.upper()}</b>", WHITEB),
          Paragraph(f"<b>{s['total']}</b><br/>Findings", CELLB),
          Paragraph(f"<b>{s['red']}</b><br/>Red", CELLB),
          Paragraph(f"<b>{s['amber']}</b><br/>Amber", CELLB),
          Paragraph(f"<b>{s['green']}</b><br/>Green", CELLB),
          Paragraph(f"<b>{s['quantum_exposed']}</b><br/>HNDL exposed", CELLB)]],
        colWidths=[doc.width * w for w in (0.22, 0.156, 0.156, 0.156, 0.156, 0.156)])
    posture.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor(_BAND_FILL.get(overall, "#059669"))),
        ("TEXTCOLOR", (1, 0), (2, 0), colors.HexColor("#dc2626")),
        ("TEXTCOLOR", (3, 0), (3, 0), colors.HexColor("#b45309")),
        ("TEXTCOLOR", (4, 0), (4, 0), colors.HexColor("#059669")),
        ("TEXTCOLOR", (5, 0), (5, 0), colors.HexColor("#dc2626")),
        ("BOX", (1, 0), (-1, 0), 0.5, colors.HexColor("#e2e8f0")),
        ("INNERGRID", (1, 0), (-1, 0), 0.5, colors.HexColor("#e2e8f0")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(posture)

    # --- readiness grade + compliance timeline ---
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Post-quantum readiness grade: {s.get('grade', '-')}</b> "
        f"({s.get('grade_score', '')}/100 &mdash; {s.get('grade_label', '')}). "
        f"{s.get('disallowed', 0)} finding(s) use already-disallowed cryptography (NIST SP 800-131A); "
        f"quantum-vulnerable public-key crypto is deprecated after 2030 and disallowed after 2035 "
        f"(NIST IR 8547), with CNSA 2.0 requiring PQC by 2031.",
        BODY))

    # --- top RED findings with PQC fixes ---
    story.append(Paragraph("Top risks &amp; migration guidance", H2))
    reds = [f for f in findings if f["band"] == "red"]
    show = (reds or findings)[:6]
    header = [Paragraph(h, CELLB) for h in ("Risk", "Score", "Algorithm", "Location", "Shelf-life", "PQC replacement")]
    table_rows = [header]
    styles = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for i, f in enumerate(show, start=1):
        band = f["band"]
        hndl = " HNDL" if f.get("mosca", {}).get("exposed") else ""
        table_rows.append([
            Paragraph(f"<b>{band.upper()}</b>", ParagraphStyle(
                "b", parent=CELLB, textColor=colors.HexColor(_BAND_FILL.get(band, "#059669")))),
            Paragraph(f"{f['risk_score']:.2f}", CELL),
            Paragraph(f"<b>{f['display']}</b>{hndl}", CELL),
            Paragraph(f"{f['location']}", CELL),
            Paragraph(f"{f['data_lifetime_years']}y", CELL),
            Paragraph(f"{f['recommendation']}", CELL),
        ])
        if hndl:
            styles.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fef2f2")))
    tbl = Table(table_rows, colWidths=[doc.width * w for w in (0.11, 0.09, 0.26, 0.21, 0.1, 0.23)], repeatRows=1)
    tbl.setStyle(TableStyle(styles))
    story.append(tbl)

    # --- rationale for the headline finding ---
    if reds:
        top = reds[0]
        story.append(Spacer(1, 8))
        story.append(Paragraph(
            f"<b>Headline:</b> {top['rationale']}", BODY))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Regulatory driver: EO 14412 (Jun 2026) + OMB M-26-15 move the federal post-quantum migration "
        "deadline to 2031. You cannot migrate what you cannot see - ECDAT is the cryptographic inventory. "
        "Mosca model: data shelf-life (X) + migration time (Y) &gt; CRQC arrival (Z) &rArr; exposed today. "
        f"MIGRATION_YEARS=3, CRQC_YEARS=7. Generated by ECDAT v0.1.0 on {datetime.date.today().isoformat()}.",
        ParagraphStyle("FOOT", parent=ss["Normal"], fontSize=7.5, leading=10,
                       textColor=colors.HexColor("#94a3b8"))))

    doc.build(story)
    return buf.getvalue()


def report_filename(target: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in target) or "repo"
    return f"ecdat-report-{safe}.pdf"
