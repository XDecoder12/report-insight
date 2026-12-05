
# DPR Insight AI - Validation Rule Documentation

## 1. Overview

DPR Insight AI implements a deterministic,
evidence-linked validation engine for reviewing
highway Detailed Project Reports.

The system identifies numerical discrepancies,
missing extracted information, potential duplicate
entries and cross-document inconsistencies.

The engine supports human review and does not
replace professional engineering judgment.

## 2. Validation Architecture

Extracted Documents
    -> Structured DocumentData
    -> Numerical Normalization
    -> Unit Normalization
    -> Validation Rules
    -> Evidence-linked Observations
    -> Dashboard and Reports

## 3. Rule Registry

| Rule ID | Description | Severity |
|---|---|---|
| VAL-001 | Missing project information | HIGH |
| VAL-002 | Missing or invalid BOQ values | HIGH |
| VAL-003 | Potential duplicate BOQ entry | MEDIUM |
| VAL-004 | BOQ arithmetic mismatch | HIGH |
| VAL-005 | Missing BOQ unit | MEDIUM |
| VAL-006 | Project length inconsistency | HIGH |
| VAL-007 | Technical parameter inconsistency | MEDIUM |
| VAL-008 | BOQ total mismatch | HIGH |
| VAL-009 | Incomplete BOQ verification | MEDIUM |
| VAL-010 | Invalid chainage format | MEDIUM |
| VAL-011 | Invalid chainage sequence | HIGH |
| VAL-012 | Chainage-derived length mismatch | HIGH |
| VAL-013 | Incomplete chainage verification | MEDIUM |

## 4. Numerical Normalization

The engine supports:

- Indian numerical grouping.
- International numerical grouping.
- INR currency symbols and prefixes.
- Decimal numbers.
- Accounting-style negative values.
- Common missing-value representations.
- Invalid and non-finite numerical input handling.

Decimal arithmetic is used for numerical validation.

Missing values are not silently replaced with zero.

## 5. Unit Normalization

Supported measurement categories:

- Length
- Area
- Volume
- Mass
- Speed
- Count
- Time
- Percentage
- INR currency scales

Compatible measurements are converted to common
base units before comparison.

Unknown or incompatible units are not compared.

## 6. BOQ Validation

### Line-item arithmetic

Expected Amount = Quantity x Rate

Difference = Stated Amount - Expected Amount

Prototype arithmetic tolerance: INR 0.01.

### Total reconciliation

Expected Total = Sum of stated line-item amounts.

Reconciliation is performed only when:

- The scope of the total is confirmed.
- Corresponding line items are available.
- Line-item amounts are valid.
- Amounts are normalized to INR.
- Subtotals and total rows are excluded
  from the line-item list.

Totals containing additional taxes or adjustments
must not be compared without appropriate treatment.

### Duplicate detection

Identical BOQ records are flagged for review.

Potential duplicates are not automatically deleted.

## 7. Cross-Document Validation

Supported parameters currently include:

- Project length.
- Number of lanes.
- Carriageway width.
- Design speed.

Measurements are normalized before comparison.

Comparisons use section identifiers when available.

Potential differences require confirmation that
documents refer to equivalent project scopes
and design conditions.

## 8. Chainage Validation

Supported chainage formats include:

- 12+500
- Km 12+500
- Ch. 12+500
- 12.5 km
- Numerical values with explicit units.

For confirmed continuous and increasing alignments:

Calculated Length = End Chainage - Start Chainage

Prototype chainage tolerance: 1 metre.

Where continuity, direction or scope cannot be
confirmed, incomplete verification is reported.

## 9. Evidence Mapping

Each observation contains:

- Unique observation ID.
- Validation rule ID.
- Category.
- Severity.
- Description.
- Expected value, where applicable.
- Actual value, where applicable.
- Numerical difference, where applicable.
- Supporting source references.
- Human review status.

Source references preserve document names,
PDF page numbers, table references,
Excel worksheet names and row numbers,
where available.

## 10. Human Review

Default observation status: PENDING.

Observations are intended to support reviewers.

Potential inconsistencies must be verified
before being treated as confirmed DPR errors.

## 11. Application Interface

The public validation function is:

validate_documents(
    documents: list[DocumentData]
) -> list[Observation]

Location:

core/validation.py

Each observation supports to_dict()
for JSON serialization and report generation.

## 12. Testing

Run all automated tests using:

python -m unittest discover -s tests -v

Test coverage includes schema construction,
synthetic fixtures, numerical normalization,
unit conversion, BOQ validation, chainage,
cross-document comparisons and regression tests.

The test data is synthetic.

Actual DPR extraction and validation accuracy
must be assessed separately using manually
verified reference data.

## 13. Limitations

- Extraction quality affects validation quality.
- Missing extracted data does not necessarily
  indicate missing information in the source.
- Unknown measurement units may be skipped.
- Complex BOQ adjustments require additional logic.
- Chainage equations require further support.
- Project and alignment scopes require verification.
- Current tolerances and severity classifications
  are prototype configuration choices.

The implemented rules are not certified IRC
or MoRTH compliance checks.

Verified engineering standards must be incorporated
separately with applicable clause references.
