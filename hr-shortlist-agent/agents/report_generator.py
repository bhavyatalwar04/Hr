"""Report Generator — produces PDF and JSON shortlist reports."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from models.schemas import ShortlistReport, CandidateScorecard, RecommendationEnum
from utils.logger import log_report_generated

OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "outputs/"))

# TalentIQ colour tokens (from Stitch DESIGN.md)
COLOR_BG = (15, 17, 23)          # #0F1117
COLOR_SURFACE = (26, 29, 39)     # #1A1D27
COLOR_ACCENT = (99, 102, 241)    # #6366F1
COLOR_TEXT = (226, 232, 240)     # #E2E8F0
COLOR_SECONDARY = (148, 163, 184) # #94A3B8
COLOR_GREEN = (34, 197, 94)      # #22C55E
COLOR_AMBER = (245, 158, 11)     # #F59E0B
COLOR_RED = (239, 68, 68)        # #EF4444
COLOR_GOLD = (234, 179, 8)       # gold rank
COLOR_SILVER = (148, 163, 184)   # silver rank
COLOR_BRONZE = (180, 120, 60)    # bronze rank


def generate_json_report(report: ShortlistReport, output_path: str | None = None) -> str:
    """
    Serialise the full ShortlistReport to a JSON file.

    Args:
        report: Completed ShortlistReport model.
        output_path: Optional override for output file path.

    Returns:
        Absolute path to the written JSON file.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if output_path is None:
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"shortlist_{ts}.json")

    data = report.model_dump(mode="json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)

    log_report_generated(
        path=output_path,
        total=report.total_candidates,
        shortlisted=report.shortlisted,
    )
    return output_path


def generate_pdf_report(report: ShortlistReport, output_path: str | None = None) -> str:
    """
    Generate a professional PDF shortlist report using ReportLab.

    Args:
        report: Completed ShortlistReport model.
        output_path: Optional override for output file path.

    Returns:
        Absolute path to the written PDF file.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            PageBreak, HRFlowable
        )
        from reportlab.lib.colors import HexColor
    except ImportError:
        raise ImportError("Install reportlab>=4.0.0 to generate PDF reports.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if output_path is None:
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"shortlist_{ts}.pdf")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    rl_bg = HexColor("#0F1117")
    rl_surface = HexColor("#1A1D27")
    rl_accent = HexColor("#6366F1")
    rl_text = HexColor("#E2E8F0")
    rl_secondary = HexColor("#94A3B8")
    rl_green = HexColor("#22C55E")
    rl_amber = HexColor("#F59E0B")
    rl_red = HexColor("#EF4444")
    rl_gold = HexColor("#EAB308")
    rl_silver = HexColor("#94A3B8")
    rl_bronze = HexColor("#B47A3C")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TITitle",
        parent=styles["Heading1"],
        fontSize=24,
        textColor=rl_text,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "TISubtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=rl_secondary,
        spaceAfter=12,
        fontName="Helvetica",
    )
    body_style = ParagraphStyle(
        "TIBody",
        parent=styles["Normal"],
        fontSize=9,
        textColor=rl_text,
        fontName="Helvetica",
    )
    label_style = ParagraphStyle(
        "TILabel",
        parent=styles["Normal"],
        fontSize=8,
        textColor=rl_secondary,
        fontName="Helvetica",
    )

    story = []

    # ── Cover Page ────────────────────────────────────────────────────────────
    story.append(Spacer(1, 30 * mm))
    story.append(Paragraph("TalentIQ", title_style))
    story.append(Paragraph("AI-Powered Shortlist Report", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=rl_accent))
    story.append(Spacer(1, 8 * mm))

    meta_data = [
        ["Role:", report.job_title],
        ["Generated:", report.generated_at.strftime("%d %B %Y, %H:%M UTC")],
        ["Total Candidates:", str(report.total_candidates)],
        ["Shortlisted (HIRE):", str(report.shortlisted)],
    ]
    meta_table = Table(meta_data, colWidths=[50 * mm, 120 * mm])
    meta_table.setStyle(TableStyle([
        ("TEXTCOLOR", (0, 0), (-1, -1), rl_text),
        ("TEXTCOLOR", (0, 0), (0, -1), rl_secondary),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [rl_surface, rl_bg]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(PageBreak())

    # ── Summary Table ─────────────────────────────────────────────────────────
    story.append(Paragraph("Ranked Candidate Summary", title_style))
    story.append(Spacer(1, 4 * mm))

    header = ["#", "Candidate", "Skills", "Exp", "Edu", "Portfolio", "Comm", "Total", "Status"]
    table_data = [header]

    for sc in report.scorecards:
        row = [
            str(sc.rank or "-"),
            sc.candidate.name[:20],
            f"{sc.skills_match.score:.1f}",
            f"{sc.experience_relevance.score:.1f}",
            f"{sc.education_certs.score:.1f}",
            f"{sc.project_portfolio.score:.1f}",
            f"{sc.communication_quality.score:.1f}",
            f"{sc.weighted_total:.2f}",
            sc.recommendation.value,
        ]
        table_data.append(row)

    col_widths = [10*mm, 45*mm, 16*mm, 14*mm, 14*mm, 16*mm, 14*mm, 16*mm, 20*mm]
    summary_table = Table(table_data, colWidths=col_widths, repeatRows=1)

    ts_style = [
        ("BACKGROUND", (0, 0), (-1, 0), rl_accent),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 1), (-1, -1), rl_text),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_surface, rl_bg]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#2D313E")),
    ]

    # Gold/Silver/Bronze left border for top 3
    rank_colors = {1: rl_gold, 2: rl_silver, 3: rl_bronze}
    for row_idx, sc in enumerate(report.scorecards[:3], start=1):
        rc = rank_colors.get(sc.rank or 99, rl_accent)
        ts_style.append(("LEFTPADDING", (0, row_idx), (0, row_idx), 0))
        ts_style.append(("LINEAFTER", (0, row_idx), (0, row_idx), 3, rc))

    # Colour-code recommendation column
    for row_idx, sc in enumerate(report.scorecards, start=1):
        if sc.recommendation == RecommendationEnum.HIRE:
            ts_style.append(("TEXTCOLOR", (-1, row_idx), (-1, row_idx), rl_green))
        elif sc.recommendation == RecommendationEnum.HOLD:
            ts_style.append(("TEXTCOLOR", (-1, row_idx), (-1, row_idx), rl_amber))
        else:
            ts_style.append(("TEXTCOLOR", (-1, row_idx), (-1, row_idx), rl_red))

    summary_table.setStyle(TableStyle(ts_style))
    story.append(summary_table)

    # ── Per-Candidate Detail Pages (Shortlisted only) ─────────────────────────
    shortlisted = [sc for sc in report.scorecards if sc.recommendation == RecommendationEnum.HIRE]
    for sc in shortlisted:
        story.append(PageBreak())
        story.append(Paragraph(f"Candidate Profile — {sc.candidate.name}", title_style))
        story.append(Paragraph(
            f"Rank #{sc.rank} · Score: {sc.weighted_total:.2f}/10 · {sc.recommendation.value}",
            subtitle_style,
        ))
        story.append(HRFlowable(width="100%", thickness=0.5, color=rl_accent))
        story.append(Spacer(1, 4 * mm))

        # Dimension scores
        dim_data = [
            ["Dimension", "Weight", "Score", "Justification"],
            ["Skills Match", "30%", f"{sc.skills_match.score:.1f}", sc.skills_match.justification[:80]],
            ["Experience", "25%", f"{sc.experience_relevance.score:.1f}", sc.experience_relevance.justification[:80]],
            ["Education", "15%", f"{sc.education_certs.score:.1f}", sc.education_certs.justification[:80]],
            ["Portfolio", "20%", f"{sc.project_portfolio.score:.1f}", sc.project_portfolio.justification[:80]],
            ["Communication", "10%", f"{sc.communication_quality.score:.1f}", sc.communication_quality.justification[:80]],
        ]
        dim_table = Table(dim_data, colWidths=[35*mm, 20*mm, 18*mm, 95*mm])
        dim_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_accent),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 1), (-1, -1), rl_text),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_surface, rl_bg]),
            ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#2D313E")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(dim_table)

        # Override indicators
        overridden_dims = [
            d for d in ["skills_match", "experience_relevance", "education_certs",
                         "project_portfolio", "communication_quality"]
            if getattr(sc, d).overridden
        ]
        if overridden_dims:
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph(f"⚠ Manual overrides applied: {', '.join(overridden_dims)}", label_style))

    # ── Override Log Appendix ─────────────────────────────────────────────────
    if report.override_log:
        story.append(PageBreak())
        story.append(Paragraph("Override Log", title_style))
        story.append(Spacer(1, 4 * mm))
        log_data = [["Timestamp", "Candidate", "Dimension", "Old", "New", "Reason", "Reviewer"]]
        for entry in report.override_log:
            log_data.append([
                str(entry.get("timestamp", ""))[:19],
                str(entry.get("candidate_hash", ""))[:12],
                str(entry.get("dimension", "")),
                str(entry.get("old_score", "")),
                str(entry.get("new_score", "")),
                str(entry.get("reason", ""))[:40],
                str(entry.get("reviewer", "")),
            ])
        log_table = Table(log_data, colWidths=[30*mm, 25*mm, 28*mm, 12*mm, 12*mm, 40*mm, 25*mm])
        log_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_accent),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("TEXTCOLOR", (0, 1), (-1, -1), rl_text),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_surface, rl_bg]),
            ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#2D313E")),
        ]))
        story.append(log_table)

    doc.build(story)

    log_report_generated(
        path=output_path,
        total=report.total_candidates,
        shortlisted=report.shortlisted,
    )
    return output_path
