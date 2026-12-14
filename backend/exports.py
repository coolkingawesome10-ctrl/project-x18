import csv
import io
from datetime import datetime, timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def generate_decisions_csv(decisions):
    """Build a UTF-8 CSV buffer for a list of Decision ORM instances."""
    text_buf = io.StringIO()
    writer = csv.writer(text_buf)
    writer.writerow(
        [
            "Decision ID",
            "Match Code",
            "Season",
            "Competition",
            "Match Date",
            "Teams",
            "Captain",
            "Over",
            "Ball Ref",
            "Phase",
            "Decision Type",
            "Title",
            "Actor",
            "Decision Quality",
            "Original Decision Score",
            "Execution Quality",
            "Luck Score",
            "Luck Label",
            "Confidence (%)",
            "Win Prob Swing (%)",
            "Overridden",
            "Override Reason",
            "Stated Plan",
            "Actual Outcome",
            "Lesson",
        ]
    )

    for d in decisions:
        m = d.match
        writer.writerow(
            [
                d.id,
                m.code,
                m.season,
                m.competition,
                m.match_date,
                f"{m.home_short} vs {m.away_short}",
                m.captain,
                d.over_num,
                d.ball_ref,
                d.phase,
                d.decision_type,
                d.title,
                d.actor,
                d.decision_score,
                d.original_decision_score,
                d.execution_score,
                d.luck_score,
                d.luck_label,
                d.confidence_score,
                d.win_prob_swing,
                "Yes" if d.is_overridden else "No",
                d.override_reason,
                d.stated_plan,
                d.actual_outcome,
                d.lesson,
            ]
        )

    byte_buf = io.BytesIO(text_buf.getvalue().encode("utf-8-sig"))
    byte_buf.seek(0)
    return byte_buf


def generate_decisions_excel(decisions, sheet_title="X18 Decision Scores"):
    """Build an .xlsx workbook with a Summary sheet and detailed Decisions sheet."""
    wb = Workbook()

    # Summary sheet
    ws_sum = wb.active
    ws_sum.title = "Summary"
    navy_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    emerald_fill = PatternFill(start_color="16A34A", end_color="16A34A", fill_type="solid")
    soft_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    title_font = Font(color="0F172A", bold=True, size=14)

    ws_sum["A1"] = "Project X18 — The Decision Score"
    ws_sum["A1"].font = title_font
    ws_sum["A2"] = "Motto: Judge the decision, not the result"
    ws_sum["A2"].font = Font(color="16A34A", italic=True, bold=True, size=11)
    ws_sum["A3"] = f"Exported: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    total = len(decisions)
    avg_dec = round(sum(d.decision_score for d in decisions) / total, 1) if total else 0
    avg_exe = round(sum(d.execution_score for d in decisions) / total, 1) if total else 0
    avg_luck = round(sum(d.luck_score for d in decisions) / total, 1) if total else 0
    avg_conf = round(sum(d.confidence_score for d in decisions) / total, 1) if total else 0

    ws_sum["A5"] = "Metric"
    ws_sum["B5"] = "Value"
    for cell in (ws_sum["A5"], ws_sum["B5"]):
        cell.fill = emerald_fill
        cell.font = header_font

    kpis = [
        ("Decisions Included", total),
        ("Average Decision Quality (/100)", avg_dec),
        ("Average Execution Quality (/100)", avg_exe),
        ("Average Luck Index (-50 to +50)", avg_luck),
        ("Average Model Confidence (%)", avg_conf),
    ]
    for idx, (label, val) in enumerate(kpis, start=6):
        ws_sum[f"A{idx}"] = label
        ws_sum[f"B{idx}"] = val
        ws_sum[f"A{idx}"].fill = soft_fill
        ws_sum[f"B{idx}"].fill = soft_fill

    ws_sum.column_dimensions["A"].width = 36
    ws_sum.column_dimensions["B"].width = 22

    # Decisions sheet
    ws = wb.create_sheet(title=sheet_title[:31])
    headers = [
        "Match",
        "Season",
        "Competition",
        "Over",
        "Phase",
        "Type",
        "Decision Title",
        "Actor",
        "Decision Quality",
        "Execution Quality",
        "Luck Score",
        "Luck Label",
        "Confidence (%)",
        "Win Prob Swing",
        "Overridden",
        "Stated Plan",
        "Actual Outcome",
        "Lesson",
    ]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = navy_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")

    for d in decisions:
        m = d.match
        ws.append(
            [
                f"{m.code} ({m.home_short} vs {m.away_short})",
                m.season,
                m.competition,
                d.over_num,
                d.phase,
                d.decision_type,
                d.title,
                d.actor,
                d.decision_score,
                d.execution_score,
                d.luck_score,
                d.luck_label,
                d.confidence_score,
                d.win_prob_swing,
                "Yes" if d.is_overridden else "No",
                d.stated_plan,
                d.actual_outcome,
                d.lesson,
            ]
        )

    widths = [24, 9, 16, 7, 14, 16, 38, 26, 15, 16, 12, 20, 14, 15, 11, 40, 32, 44]
    for i, w in enumerate(widths, start=1):
        col_letter = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[col_letter].width = w

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def generate_post_match_pdf(match, top_decisions):
    """Build a styled Post-Match Debrief Report PDF using ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Project X18 Post-Match Report - {match.code}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "X18Title",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#FFFFFF"),
        spaceAfter=2,
    )
    motto_style = ParagraphStyle(
        "X18Motto",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#86EFAC"),
    )
    h2_style = ParagraphStyle(
        "X18H2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "X18Body",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )
    small_style = ParagraphStyle(
        "X18Small",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
    )

    story = []

    # Header Banner
    banner_data = [
        [
            Paragraph("Project X18 — Post-Match Decision Report", title_style),
            Paragraph(f"{match.code}<br/>{match.match_date}", motto_style),
        ],
        [
            Paragraph("Judge the decision, not the result.", motto_style),
            Paragraph(f"{match.competition} · Season {match.season}", motto_style),
        ],
    ]
    banner = Table(banner_data, colWidths=[125 * mm, 53 * mm])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 8))

    # Match Scorecard & Metadata
    meta_rows = [
        [
            Paragraph(f"<b>Fixture:</b> {match.home_team} ({match.home_score}) vs {match.away_team} ({match.away_score})", body_style),
            Paragraph(f"<b>Result:</b> {match.result_summary}", body_style),
        ],
        [
            Paragraph(f"<b>Focus Team / Captain:</b> {match.focus_team} · {match.captain}", body_style),
            Paragraph(f"<b>Venue:</b> {match.venue}", body_style),
        ],
        [
            Paragraph(f"<b>Conditions:</b> {match.pitch_conditions}", small_style),
            Paragraph(f"<b>Updated By:</b> {match.executive_updated_by}", small_style),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[100 * mm, 78 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Overall Separated Scores
    all_decs = match.decisions
    cnt = len(all_decs)
    avg_dec = round(sum(d.decision_score for d in all_decs) / cnt, 1) if cnt else 0
    avg_exe = round(sum(d.execution_score for d in all_decs) / cnt, 1) if cnt else 0
    avg_luck = round(sum(d.luck_score for d in all_decs) / cnt, 1) if cnt else 0
    avg_conf = round(sum(d.confidence_score for d in all_decs) / cnt, 1) if cnt else 0

    kpi_table = Table(
        [
            ["Decision Quality", "Execution Quality", "Net Luck Index", "Model Confidence"],
            [f"{avg_dec} / 100", f"{avg_exe} / 100", f"{avg_luck:+}", f"{avg_conf}%"],
        ],
        colWidths=[44.5 * mm] * 4,
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#FFFFFF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
                ("TEXTCOLOR", (0, 1), (0, 1), colors.HexColor("#16A34A")),
                ("TEXTCOLOR", (1, 1), (-1, 1), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("FONTSIZE", (0, 1), (-1, 1), 13),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)

    # Executive Summary
    story.append(Paragraph("Executive Debrief Summary", h2_style))
    summary_box = Table(
        [[Paragraph(match.executive_summary or "No summary recorded.", body_style)]],
        colWidths=[178 * mm],
    )
    summary_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#16A34A")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(summary_box)

    # Top Influential Decisions
    story.append(Paragraph(f"Top {len(top_decisions)} Influential Decisions (Process vs Execution vs Luck)", h2_style))

    dec_rows = [
        [
            Paragraph("<b>Over / Phase</b>", small_style),
            Paragraph("<b>Decision & Traditional View</b>", small_style),
            Paragraph("<b>Dec</b>", small_style),
            Paragraph("<b>Exe</b>", small_style),
            Paragraph("<b>Luck</b>", small_style),
            Paragraph("<b>Lesson / Action</b>", small_style),
        ]
    ]
    for d in top_decisions:
        override_tag = " [Overridden]" if d.is_overridden else ""
        dec_rows.append(
            [
                Paragraph(f"Ov {d.over_num}<br/>{d.phase}", small_style),
                Paragraph(f"<b>{d.title}{override_tag}</b><br/><i>{d.traditional_view}</i>", small_style),
                Paragraph(f"<b>{d.decision_score}</b>", body_style),
                Paragraph(f"<b>{d.execution_score}</b>", body_style),
                Paragraph(f"<b>{d.luck_score:+}</b><br/>{d.luck_label}", small_style),
                Paragraph(d.lesson, small_style),
            ]
        )

    dec_table = Table(
        dec_rows,
        colWidths=[22 * mm, 56 * mm, 13 * mm, 13 * mm, 24 * mm, 50 * mm],
        repeatRows=1,
    )
    dec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(dec_table)
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "Project X18 Decision Score separates Decision Quality (judged strictly on pre-decision context), "
            "Execution Quality (plan adherence), and Luck (uncontrolled variance).",
            small_style,
        )
    )

    doc.build(story)
    buf.seek(0)
    return buf
