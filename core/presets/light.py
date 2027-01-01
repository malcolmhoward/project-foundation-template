# core/presets/light.py
# Light preset - Basic governance

"""
Light preset for Project Foundation Template.

Adds basic governance to the minimal preset:
- Code of Conduct for community standards
- Security policy for vulnerability reporting
- Changelog for version history

This preset is for:
- Small open source projects
- Projects expecting some external contributions
- Teams wanting basic governance without overhead
"""

LIGHT_PRESET = {
    "name": "light",
    "description": "Basic governance - adds Code of Conduct, Security, Changelog to minimal",
    "principles": [
        "readme",
        "contributing",
        "license",
        "code-of-conduct",
        "security",
        "changelog",
    ],
    # "features" is not written here: core/presets computes it from the principle
    # list above when the package is imported (ADR 0012).
    "recommended_for": [
        "Small open source projects",
        "Projects with occasional contributors",
        "Teams wanting basic governance",
    ],
}
