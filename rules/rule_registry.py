
"""
Central validation rule registry for DPR Insight AI.
"""

RULE_REGISTRY = {

    "VAL-001": {
        "title": "Missing project information",
        "category": "COMPLETENESS",
        "severity": "HIGH",
        "description": "Required project information is unavailable."
    },

    "VAL-002": {
        "title": "Missing BOQ numeric values",
        "category": "BOQ",
        "severity": "HIGH",
        "description": "Quantity, rate or amount is missing."
    },

    "VAL-003": {
        "title": "Potential duplicate BOQ entry",
        "category": "BOQ",
        "severity": "MEDIUM",
        "description": "Identical BOQ entries require review."
    },

    "VAL-004": {
        "title": "BOQ arithmetic mismatch",
        "category": "BOQ",
        "severity": "HIGH",
        "description": "Quantity multiplied by rate differs from stated amount."
    },

    "VAL-005": {
        "title": "Missing BOQ unit",
        "category": "BOQ",
        "severity": "MEDIUM",
        "description": "Unit of measurement is missing."
    },

    "VAL-006": {
        "title": "Project length inconsistency",
        "category": "CROSS_DOCUMENT",
        "severity": "HIGH",
        "description": "Project length differs across documents."
    },

    "VAL-007": {
        "title": "Technical parameter inconsistency",
        "category": "CROSS_DOCUMENT",
        "severity": "MEDIUM",
        "description": "Technical parameters differ across documents and require review."
    },
    
    
    "VAL-008": {
        "title": "BOQ total mismatch",
        "category": "BOQ",
        "severity": "HIGH",
        "description": (
            "Sum of stated BOQ line-item amounts "
            "differs from the reported BOQ total."
        )
    },

    "VAL-009": {
        "title": "BOQ total verification incomplete",
        "category": "BOQ",
        "severity": "MEDIUM",
        "description": (
            "BOQ total cannot be reliably verified "
            "because required information is unavailable."
        )
    },
    
    
    "VAL-010": {
        "title": "Invalid chainage format",
        "category": "CHAINAGE",
        "severity": "MEDIUM",
        "description": (
            "Extracted chainage could not be "
            "interpreted reliably."
        )
    },

    "VAL-011": {
        "title": "Invalid chainage sequence",
        "category": "CHAINAGE",
        "severity": "HIGH",
        "description": (
            "End chainage precedes start chainage "
            "for an increasing alignment."
        )
    },

    "VAL-012": {
        "title": "Chainage-derived length mismatch",
        "category": "CHAINAGE",
        "severity": "HIGH",
        "description": (
            "Calculated chainage length differs "
            "from the stated section length."
        )
    },

    "VAL-013": {
        "title": "Incomplete chainage verification",
        "category": "CHAINAGE",
        "severity": "MEDIUM",
        "description": (
            "Required information or alignment "
            "conditions could not be confirmed."
        )
    },



}


def get_rule(rule_id: str) -> dict:

    if rule_id not in RULE_REGISTRY:
        raise ValueError(
            f"Unknown validation rule: {rule_id}"
        )

    return RULE_REGISTRY[rule_id].copy()


def get_all_rules() -> dict:

    return {
        rule_id: rule.copy()
        for rule_id, rule in RULE_REGISTRY.items()
    }
