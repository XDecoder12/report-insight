
"""
Synthetic test data for DPR Insight AI.

Contains intentionally introduced errors for
testing the validation engine.

This data is fictional and does not represent
actual NHAI project documents.
"""

from core.schemas import (
    SourceReference,
    ExtractedFact,
    BOQItem,
    DocumentData,
)


def create_mock_documents() -> list[DocumentData]:

    # ==========================================
    # DOCUMENT 1: DETAILED PROJECT REPORT
    # ==========================================

    dpr = DocumentData(
        document_name="Sample_DPR.pdf",
        document_type="DPR"
    )

    dpr.facts = [

        ExtractedFact(
            field_name="project_name",
            value="Synthetic Highway Project",
            category="PROJECT",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=1
            )
        ),

        ExtractedFact(
            field_name="project_length",
            value=45.6,
            unit="km",
            category="TECHNICAL",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=5
            )
        ),

        ExtractedFact(
            field_name="number_of_lanes",
            value=4,
            category="GEOMETRY",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=8
            )
        ),

        ExtractedFact(
            field_name="carriageway_width",
            value=7.0,
            unit="m",
            category="GEOMETRY",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=8
            )
        ),

        ExtractedFact(
            field_name="design_speed",
            value=100,
            unit="km/h",
            category="GEOMETRY",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=10
            )
        ),

        ExtractedFact(
            field_name="completion_period",
            value=None,
            unit="months",
            category="PROJECT",
            source=SourceReference(
                document_name="Sample_DPR.pdf",
                page_number=12
            )
        )
    ]

    # ==========================================
    # DOCUMENT 2: TECHNICAL SCHEDULE
    # ==========================================

    schedule = DocumentData(
        document_name="Technical_Schedule.pdf",
        document_type="TECHNICAL_SCHEDULE"
    )

    schedule.facts = [

        ExtractedFact(
            field_name="project_length",
            value=46.2,
            unit="km",
            category="TECHNICAL",
            source=SourceReference(
                document_name="Technical_Schedule.pdf",
                page_number=2,
                table_reference="Table 1"
            )
        ),

        ExtractedFact(
            field_name="number_of_lanes",
            value=4,
            category="GEOMETRY",
            source=SourceReference(
                document_name="Technical_Schedule.pdf",
                page_number=3
            )
        ),

        ExtractedFact(
            field_name="carriageway_width",
            value=7.0,
            unit="m",
            category="GEOMETRY",
            source=SourceReference(
                document_name="Technical_Schedule.pdf",
                page_number=3
            )
        ),

        ExtractedFact(
            field_name="design_speed",
            value=80,
            unit="km/h",
            category="GEOMETRY",
            source=SourceReference(
                document_name="Technical_Schedule.pdf",
                page_number=4
            )
        )
    ]

    # ==========================================
    # DOCUMENT 3: BILL OF QUANTITIES
    # ==========================================

    boq = DocumentData(
        document_name="Sample_BOQ.xlsx",
        document_type="BOQ"
    )

    boq_rows = [
        (
            "BOQ-001",
            "Earthwork excavation",
            "m3", 100, 500, 50000
        ),
        (
            "BOQ-002",
            "Granular sub-base",
            "m3", 200, 750, 160000
        ),
        (
            "BOQ-003",
            "Wet mix macadam",
            "m3", 150, 400, 60000
        ),
        (
            "BOQ-003",
            "Wet mix macadam",
            "m3", 150, 400, 60000
        ),
        (
            "BOQ-004",
            "Bituminous work",
            "m3", None, 600, 30000
        ),
        (
            "BOQ-005",
            "Road marking",
            None, 50, 300, 15000
        ),
    ]

    for row_number, row in enumerate(
        boq_rows, start=2
    ):

        code, desc, unit, qty, rate, amount = row

        boq.boq_items.append(
            BOQItem(
                item_code=code,
                description=desc,
                unit=unit,
                quantity=qty,
                rate=rate,
                amount=amount,
                source=SourceReference(
                    document_name="Sample_BOQ.xlsx",
                    sheet_name="BOQ",
                    row_number=row_number
                )
            )
        )
        
        
    boq.facts.append(
        ExtractedFact(
            field_name="boq_total",
            value=390000,
            unit="INR",
            category="FINANCIAL",
            source=SourceReference(
                document_name="Sample_BOQ.xlsx",
                sheet_name="BOQ",
                row_number=8
            ),
            metadata={
                "section_id": "",
                "scope_complete": True
            }
        )
    )


    return [dpr, schedule, boq]
