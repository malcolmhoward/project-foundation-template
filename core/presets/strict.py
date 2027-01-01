# core/presets/strict.py
# Strict preset - Comprehensive governance

"""
Strict preset for Project Foundation Template.

Comprehensive governance for security-conscious projects:
- All standard preset features
- Enhanced security policy
- Secrets detection with pre-commit hooks
- Architecture Decision Records

This preset is for:
- Projects handling sensitive data
- Security-focused development
- Teams requiring audit trails
- Projects with compliance requirements
"""

STRICT_PRESET = {
    "name": "strict",
    "description": "Comprehensive governance - adds security features and ADR to standard",
    "principles": [
        "readme",
        "contributing",
        "license",
        "code-of-conduct",
        "security",
        "enhanced-security",
        "secrets-detection",
        "changelog",
        "issue-templates",
        "pr-template",
        "ci-workflow",
        "adr",
    ],
    # "features" is not written here: core/presets computes it from the principle
    # list above when the package is imported (ADR 0012).
    "recommended_for": [
        "Security-sensitive projects",
        "Projects with compliance requirements",
        "Teams requiring audit trails",
        "Enterprise development",
    ],
}
