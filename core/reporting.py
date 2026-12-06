"""
Reporting module for DPR Insight AI.

Generates CSV and PDF validation reports from DocumentData
and Observation objects without fabricating unsupported claims.
"""

from __future__ import annotations

import csv
import html
from collections import Counter
from datetime import datetime
from io import BytesIO, StringIO
from typing import Iterable

import pymupdf

from core.schemas import DocumentData, Observation, SourceReference


def format_evidence(evidence: Iterable[SourceReference]) -> str:
    parts = []
    for ref in evidence:
        loc = [ref.document_name]
        if ref.page_number is not None:
            loc.append(f"Page {ref.page_number}")
        if ref.table_reference:
            loc.append(ref.table_reference)
        if ref.sheet_name:
            loc.append(f"Sheet {ref.sheet_name}")
        if ref.row_number is not None:
            loc.append(f"Row {ref.row_number}")
        entry = " | ".join(loc)
        if ref.excerpt:
            entry += f" ({ref.excerpt[:80]})"
        parts.append(entry)
    return "; ".join(parts) if parts else "No source reference"


def observations_to_csv_bytes(observations: list[Observation]) -> bytes:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Observation ID",
        "Rule ID",
        "Category",
        "Severity",
        "Title",
        "Description",
        "Expected Value",
        "Actual Value",
        "Difference",
        "Review Status",
        "Remarks",
        "Evidence Sources",
        "Standard Reference",
    ])

    for obs in observations:
        writer.writerow([
            obs.observation_id,
            obs.rule_id,
            obs.category,
            obs.severity,
            obs.title,
            obs.description,
            "" if obs.expected_value is None else obs.expected_value,
            "" if obs.actual_value is None else obs.actual_value,
            "" if obs.difference is None else obs.difference,
            obs.review_status,
            obs.remarks,
            format_evidence(obs.evidence),
            obs.standard_reference or "",
        ])

    return output.getvalue().encode("utf-8-sig")


def generate_pdf_report(
    documents: list[DocumentData],
    observations: list[Observation],
    max_observations: int = 250,
) -> bytes:
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    sev_counts = Counter(o.severity for o in observations)
    status_counts = Counter(o.review_status for o in observations)
    rule_counts = Counter((o.rule_id, o.category, o.severity) for o in observations)

    doc_rows_html = "".join(
        f"<tr>"
        f"<td>{html.escape(d.document_name)}</td>"
        f"<td>{html.escape(d.document_type)}</td>"
        f"<td>{len(d.facts)}</td>"
        f"<td>{len(d.boq_items)}</td>"
        f"<td>{len(d.extraction_warnings)}</td>"
        f"</tr>"
        for d in documents
    )

    rule_rows_html = "".join(
        f"<tr>"
        f"<td><b>{html.escape(rule_id)}</b></td>"
        f"<td>{html.escape(cat)}</td>"
        f"<td>{html.escape(sev)}</td>"
        f"<td>{count}</td>"
        f"</tr>"
        for (rule_id, cat, sev), count in sorted(rule_counts.items())
    )

    fact_rows_html = "".join(
        f"<tr>"
        f"<td>{html.escape(d.document_name)}</td>"
        f"<td>{html.escape(f.field_name)}</td>"
        f"<td>{html.escape(str(f.value))} {html.escape(f.unit or '')}</td>"
        f"<td>Page {f.source.page_number or '-'}</td>"
        f"</tr>"
        for d in documents
        for f in d.facts[:12]
    )

    shown_observations = observations[:max_observations]
    obs_rows_html = "".join(
        f"<tr>"
        f"<td><b>{html.escape(o.rule_id)}</b><br/>{html.escape(o.severity)}</td>"
        f"<td>{html.escape(o.category)}</td>"
        f"<td><b>{html.escape(o.title)}</b><br/>{html.escape(o.description)}</td>"
        f"<td>{html.escape(format_evidence(o.evidence))}</td>"
        f"<td>{html.escape(o.review_status)}"
        + (f"<br/><i>{html.escape(o.remarks)}</i>" if o.remarks else "")
        + "</td></tr>"
        for o in shown_observations
    )

    truncation_note = ""
    if len(observations) > max_observations:
        truncation_note = (
            f"<p><i>Note: Showing first {max_observations} of {len(observations)} "
            f"observations in PDF. Download the CSV report for the complete list.</i></p>"
        )

    report_html = f"""
    <html>
    <head>
      <style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9pt; color: #1f2937; }}
        h1 {{ font-size: 16pt; color: #0f172a; margin-bottom: 4px; }}
        h2 {{ font-size: 11.5pt; color: #1e3a8a; margin-top: 12px; margin-bottom: 5px; }}
        p.meta {{ font-size: 8.5pt; color: #475569; margin-top: 0; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 5px; margin-bottom: 10px; }}
        th {{ background-color: #e2e8f0; color: #0f172a; text-align: left; padding: 5px; border: 1px solid #cbd5e1; font-size: 8.5pt; }}
        td {{ padding: 5px; border: 1px solid #cbd5e1; vertical-align: top; font-size: 8pt; }}
        .note {{ font-size: 8pt; color: #475569; background: #f8fafc; padding: 6px; border: 1px solid #cbd5e1; }}
      </style>
    </head>
    <body>
      <h1>DPR Insight AI — Validation Report</h1>
      <p class="meta">Generated: {html.escape(generated_at)} | Documents: {len(documents)} | Total Observations: {len(observations)}</p>
      <div class="note">
        Deterministic prototype validation summary based strictly on extracted document data and source references.
        Observations support human engineering review and do not replace certified compliance audits.
      </div>

      <h2>1. Executive Summary</h2>
      <p>
        <b>Severity:</b> CRITICAL={sev_counts['CRITICAL']}, HIGH={sev_counts['HIGH']},
        MEDIUM={sev_counts['MEDIUM']}, LOW={sev_counts['LOW']}, INFO={sev_counts['INFO']}<br/>
        <b>Review Status:</b> PENDING={status_counts['PENDING']}, ACCEPTED={status_counts['ACCEPTED']},
        REJECTED={status_counts['REJECTED']}, RESOLVED={status_counts['RESOLVED']}
      </p>

      <h2>2. Processed Documents</h2>
      <table>
        <thead>
          <tr><th>Document</th><th>Type</th><th>Facts</th><th>BOQ Items</th><th>Warnings</th></tr>
        </thead>
        <tbody>{doc_rows_html or '<tr><td colspan="5">No documents</td></tr>'}</tbody>
      </table>

      <h2>3. Rule Breakdown</h2>
      <table>
        <thead>
          <tr><th>Rule ID</th><th>Category</th><th>Severity</th><th>Count</th></tr>
        </thead>
        <tbody>{rule_rows_html or '<tr><td colspan="4">No observations</td></tr>'}</tbody>
      </table>

      <h2>4. Key Extracted Facts</h2>
      <table>
        <thead>
          <tr><th>Document</th><th>Parameter</th><th>Extracted Value</th><th>Source</th></tr>
        </thead>
        <tbody>{fact_rows_html or '<tr><td colspan="4">No extracted facts</td></tr>'}</tbody>
      </table>

      <h2>5. Validation Observations</h2>
      {truncation_note}
      <table>
        <thead>
          <tr><th style="width:12%">Rule / Sev</th><th style="width:12%">Category</th><th style="width:36%">Finding</th><th style="width:26%">Evidence Source</th><th style="width:14%">Review</th></tr>
        </thead>
        <tbody>{obs_rows_html or '<tr><td colspan="5">No observations</td></tr>'}</tbody>
      </table>
    </body>
    </html>
    """

    story = pymupdf.Story(html=report_html)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)

    pdf_buffer = BytesIO()
    writer = pymupdf.DocumentWriter(pdf_buffer)
    more = 1
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device, None)
        writer.end_page()
    writer.close()

    return pdf_buffer.getvalue()
