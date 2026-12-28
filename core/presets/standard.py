# core/presets/standard.py
# Standard preset - Recommended starting point

"""
Standard preset for Project Foundation Template.

The recommended starting point for most projects:
- All light preset features
- GitHub issue and PR templates
- CI workflow for automated testing

This preset is for:
- Active open source projects
- Projects expecting regular contributions
- Teams wanting professional project structure
"""

STANDARD_PRESET = {
    "name": "standard",
    "description": "Recommended starting point - adds GitHub templates and CI to light",
    "principles": [
        "readme",
        "contributing",
        "license",
        "code-of-conduct",
        "security",
        "changelog",
        "issue-templates",
        "pr-template",
        "ci-workflow",
    ],
    # "features" is not written here: core/presets computes it from the principle
    # list above when the package is imported (ADR 0012).
    "recommended_for": [
        "Active open source projects",
        "Projects with regular contributions",
        "Professional project structure",
    ],
}
