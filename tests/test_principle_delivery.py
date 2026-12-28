"""
How principles reach generated projects (ADR 0012, step 2).

WHAT: Tests for the principle map, preset features computed from it, docs/PRINCIPLES.md,
      the grouped education shown before it, `--show-principle`, and the records of a run.
WHY:  Presets used to ignore their principle lists: strict (12 principles) and enterprise
      (30) generated the same files, and 16 principles never reached a project (#116).
HOW:  Every subprocess runs with a temporary home directory, so tests never write to the
      real ~/.project_foundation_logs. In-process runs call generate_foundation(), which
      doesn't write the usage log.

Run with: pytest tests/test_principle_delivery.py -v
"""

import contextlib
import io
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.config import apply_preset_to_args, build_parser, preset_enabled_args  # noqa: E402
from core.generator import EthicalFoundationGenerator  # noqa: E402
from core.presets import (  # noqa: E402
    ENTERPRISE_PRESET,
    LIGHT_PRESET,
    MINIMAL_PRESET,
    PRESETS,
    STANDARD_PRESET,
    STRICT_PRESET,
    feature_name,
    features_for_principles,
    get_preset,
)
from core.principles import (  # noqa: E402
    ALL_EDUCATION,
    ALL_PRINCIPLES,
    EDUCATION_ONLY_PRINCIPLES,
    PRINCIPLE_ARGS,
    get_education_only_principles,
    get_principle_args,
)
from core.templates import generate_principles_content  # noqa: E402
from core.templates.onboarding import PRINCIPLE_SECTION_PROMPT  # noqa: E402

PROMPT = "[REPLACE: how this project applies it, or why it doesn't]"


def run(*args, home, cwd=None):
    """Run the generator with an isolated home directory."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", HOME=str(home), USERPROFILE=str(home))
    return subprocess.run(
        [sys.executable, str(ROOT / "generate_foundation.py"), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=cwd,
    )


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


def generate(out, home, *extra):
    return run("--project-name", "Demo", "--author-name", "Example Author",
               "--non-interactive", "--accept-terms", "--output-dir", str(out), *extra, home=home)


def files_in(out):
    return sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())


def make_generator(out, *cli, preset=None):
    """A generator built as main() builds it: parsed arguments, then the preset applied."""
    argv = ["--project-name", "Demo", "--author-name", "Example Author",
            "--output-dir", str(out), *cli]
    if preset:
        argv += ["--preset", preset]
    args = build_parser().parse_args(argv)
    if preset:
        args = apply_preset_to_args(args, get_preset(preset))
    return EthicalFoundationGenerator(args)


def run_generation(generator, answers="yes"):
    """Run generate_foundation() without waiting; return (output, sleeps, questions asked)."""
    out = io.StringIO()
    with patch("core.generator.time.sleep") as sleep, \
            patch("builtins.input", return_value=answers) as asked, \
            contextlib.redirect_stdout(out):
        assert generator.generate_foundation() is True
    return out.getvalue(), sleep, asked


# ---------------------------------------------------------------- 1. the principle map

class TestPrincipleMap:
    def test_every_principle_is_in_exactly_one_of_the_two(self):
        """A new principle must be added to the map or to the education-only list."""
        mapped, education_only = set(PRINCIPLE_ARGS), set(EDUCATION_ONLY_PRINCIPLES)
        assert mapped & education_only == set(), "in both the map and the education-only list"
        assert mapped | education_only == set(ALL_PRINCIPLES), (
            "missing: %s; unknown: %s" % (sorted(set(ALL_PRINCIPLES) - mapped - education_only),
                                          sorted((mapped | education_only) - set(ALL_PRINCIPLES))))
        assert len(EDUCATION_ONLY_PRINCIPLES) == len(education_only), "listed twice"

    def test_counts_match_the_adr(self):
        assert len(PRINCIPLE_ARGS) == 14
        assert len(EDUCATION_ONLY_PRINCIPLES) == 16

    def test_every_mapped_argument_is_a_generator_option(self):
        dests = {action.dest for action in build_parser()._actions}
        for principle_id, arg_names in PRINCIPLE_ARGS.items():
            assert isinstance(arg_names, tuple), principle_id
            for arg_name in arg_names:
                assert arg_name in dests, f"{principle_id} maps to unknown argument {arg_name}"

    def test_always_written_principles_have_no_argument(self):
        for principle_id in ("readme", "contributing", "license"):
            assert PRINCIPLE_ARGS[principle_id] == ()

    def test_issue_and_pr_templates_share_one_argument(self):
        assert PRINCIPLE_ARGS["issue-templates"] == ("include_github_templates",)
        assert PRINCIPLE_ARGS["pr-template"] == ("include_github_templates",)

    def test_security_principles_have_their_own_arguments(self):
        assert PRINCIPLE_ARGS["security"] == ("include_security",)
        assert PRINCIPLE_ARGS["enhanced-security"] == ("include_enhanced_security",)

    def test_glossary_and_maintainers_are_mapped(self):
        assert PRINCIPLE_ARGS["glossary"] == ("include_glossary",)
        assert PRINCIPLE_ARGS["maintainers"] == ("include_maintainers",)

    def test_gitignore_is_outside_the_map(self):
        assert "gitignore" not in PRINCIPLE_ARGS
        assert "gitignore" not in EDUCATION_ONLY_PRINCIPLES

    def test_pre_commit_hooks_is_education_only(self):
        """secrets-detection writes .pre-commit-config.yaml; pre-commit-hooks has no file."""
        assert "pre-commit-hooks" in EDUCATION_ONLY_PRINCIPLES
        assert PRINCIPLE_ARGS["secrets-detection"] == ("include_secrets_detection",)

    def test_the_old_map_is_not_a_second_list(self):
        """One map, not two: PRESET_FEATURE_ARGS is no longer written out in core/config.py.

        The deprecated name is built from the principle map (tests/test_deprecations.py).
        """
        source = (ROOT / "core" / "config.py").read_text(encoding="utf-8")
        assert "PRESET_FEATURE_ARGS = " not in source

    def test_helpers(self):
        assert get_principle_args(["readme", "adr", "roadmap", "no-such"]) == {"include_adr"}
        assert get_education_only_principles(
            ["roadmap", "readme", "accessibility", "roadmap"]) == ["roadmap", "accessibility"]


# ---------------------------------------------------------------- 2. computed features

FEATURE_KEYS = {
    "readme", "contributing", "license", "gitignore", "code_of_conduct", "security",
    "changelog", "issue_templates", "pr_template", "enhanced_security", "secrets_detection",
    "adr", "ci_workflow", "glossary", "maintainers",
}


class TestComputedFeatures:
    @pytest.mark.parametrize("name", list(PRESETS))
    def test_every_key_is_present(self, name):
        """Code that reads `features[...]` keeps working: no key is ever missing."""
        assert set(PRESETS[name]["features"]) == FEATURE_KEYS
        assert all(isinstance(value, bool) for value in PRESETS[name]["features"].values())

    @pytest.mark.parametrize("name", list(PRESETS))
    def test_features_follow_the_principle_list(self, name):
        preset = PRESETS[name]
        for principle_id in PRINCIPLE_ARGS:
            assert preset["features"][feature_name(principle_id)] == (
                principle_id in preset["principles"]), principle_id
        assert preset["features"]["gitignore"] is True
        assert preset["features"] == features_for_principles(preset["principles"])

    def test_every_route_to_a_preset_sees_the_features(self):
        import importlib
        for name, constant in [("minimal", MINIMAL_PRESET), ("light", LIGHT_PRESET),
                               ("standard", STANDARD_PRESET), ("strict", STRICT_PRESET),
                               ("enterprise", ENTERPRISE_PRESET)]:
            module = importlib.import_module(f"core.presets.{name}")
            assert get_preset(name) is constant is PRESETS[name]
            assert getattr(module, f"{name.upper()}_PRESET") is constant
            assert "features" in constant

    def test_preset_modules_do_not_write_features_by_hand(self):
        """Two lists would drift again; the modules carry only the principle list."""
        for name in PRESETS:
            source = (ROOT / "core" / "presets" / f"{name}.py").read_text(encoding="utf-8")
            assert '"features": {' not in source, name

    def test_expected_arguments_per_preset(self):
        standard = {"include_coc", "include_security", "include_changelog",
                    "include_github_templates", "include_ci"}
        strict = standard | {"include_enhanced_security", "include_secrets_detection",
                             "include_adr"}
        assert preset_enabled_args(MINIMAL_PRESET) == set()
        assert preset_enabled_args(LIGHT_PRESET) == {
            "include_coc", "include_security", "include_changelog"}
        assert preset_enabled_args(STANDARD_PRESET) == standard
        assert preset_enabled_args(STRICT_PRESET) == strict
        assert preset_enabled_args(ENTERPRISE_PRESET) == strict | {
            "include_glossary", "include_maintainers"}

    def test_a_dictionary_with_only_features_still_works(self):
        from argparse import Namespace
        args = apply_preset_to_args(Namespace(include_ci=False),
                                    {"features": {"ci_workflow": True, "glossary": True}})
        assert args.include_ci is True and args.include_glossary is True
        assert args.education_only_principles == []

    def test_a_dictionary_with_only_principles_works(self):
        from argparse import Namespace
        args = apply_preset_to_args(Namespace(), {"principles": ["readme", "adr", "roadmap"]})
        assert args.include_adr is True
        assert args.education_only_principles == ["roadmap"]

    def test_only_enterprise_lists_education_only_principles(self):
        for name, preset in PRESETS.items():
            listed = get_education_only_principles(preset["principles"])
            if name == "enterprise":
                assert sorted(listed) == sorted(EDUCATION_ONLY_PRINCIPLES)
            else:
                assert listed == [], name


# ---------------------------------------------------------------- end-to-end, per preset

CORE = [".gitignore", "CONTRIBUTING.md", "FOUNDATION_NOTICE.md", "LICENSE", "README.md"]
LIGHT = CORE + ["CHANGELOG.md", "CODE_OF_CONDUCT.md", "SECURITY.md"]
STANDARD = LIGHT + [".github/ISSUE_TEMPLATE/bug_report.md",
                    ".github/ISSUE_TEMPLATE/feature_request.md",
                    ".github/PULL_REQUEST_TEMPLATE.md",
                    ".github/workflows/ci.yml", ".github/workflows/pr-validation.yml"]
STRICT = STANDARD + [".hooks/detect-secrets.sh", ".pre-commit-config.yaml",
                     "docs/adr/0001-record-architecture-decisions.md", "docs/adr/README.md",
                     "docs/adr/template.md"]
ENTERPRISE = STRICT + ["GLOSSARY.md", "MAINTAINERS.md", "docs/PRINCIPLES.md"]

# The files each choice wrote on main before this change (2526d01), except enterprise,
# which wrote strict's files and gains the last three.
EXPECTED_FILES = {
    None: CORE, "none": CORE, "minimal": CORE, "light": LIGHT, "standard": STANDARD,
    "strict": STRICT, "enterprise": ENTERPRISE,
}


class TestGeneratedFilesPerPreset:
    @pytest.mark.parametrize("preset", list(EXPECTED_FILES))
    def test_files_written(self, tmp_path, home, preset):
        out = tmp_path / "out"
        r = generate(out, home, *(["--preset", preset] if preset else []))
        assert r.returncode == 0, r.stdout + r.stderr
        assert files_in(out) == sorted(EXPECTED_FILES[preset])

    def test_enterprise_gains_exactly_three_files_over_strict(self):
        assert sorted(set(ENTERPRISE) - set(STRICT)) == [
            "GLOSSARY.md", "MAINTAINERS.md", "docs/PRINCIPLES.md"]

    def test_all_without_a_preset_writes_no_principles_file(self, tmp_path, home):
        """--all turns on every file-generating argument; it has no principle list."""
        out = tmp_path / "out"
        assert generate(out, home, "--all").returncode == 0
        assert (out / "GLOSSARY.md").exists()
        assert not (out / "docs" / "PRINCIPLES.md").exists()

    def test_enterprise_writes_one_security_file_the_enhanced_one(self, tmp_path, home):
        out = tmp_path / "out"
        assert generate(out, home, "--preset", "enterprise").returncode == 0
        assert [f for f in files_in(out) if "SECURITY" in f.upper()] == ["SECURITY.md"]
        from core.templates import generate_security_content
        assert (out / "SECURITY.md").read_text(encoding="utf-8") != generate_security_content()

    def test_preset_from_the_config_file_writes_the_principles_file(self, tmp_path, home):
        cwd = tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text('{"preset": "enterprise"}', encoding="utf-8")
        out = tmp_path / "out"
        r = run("--project-name", "Demo", "--author-name", "Example Author", "--non-interactive",
                "--accept-terms", "--output-dir", str(out), home=home, cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (out / "docs" / "PRINCIPLES.md").exists()
        # ... and `--preset none` on the command line cancels it
        other = tmp_path / "other"
        r = run("--project-name", "Demo", "--author-name", "Example Author", "--non-interactive",
                "--accept-terms", "--output-dir", str(other), "--preset", "none", home=home,
                cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
        assert files_in(other) == sorted(CORE)


# ---------------------------------------------------------------- 3. docs/PRINCIPLES.md

# Section headings are link targets in generated projects, so they must not change between
# PFT versions (ADR 0012, Decision 2). If this test fails because a principle was renamed,
# the rename breaks links in existing projects: keep the old name, or record the break.
PINNED_HEADINGS = {
    "quality-assurance": "## Quality Assurance (`quality-assurance`)",
    "code-standards": "## Code Standards (`code-standards`)",
    "performance-standards": "## Performance Standards (`performance-standards`)",
    "compliance-policy": "## Compliance Policy (`compliance-policy`)",
    "audit-logging": "## Audit Logging (`audit-logging`)",
    "versioning": "## Versioning (`versioning`)",
    "dependency-scanning": "## Dependency Scanning (`dependency-scanning`)",
    "container-support": "## Container Support (`container-support`)",
    "internationalization": "## Internationalization (`internationalization`)",
    "accessibility": "## Accessibility (`accessibility`)",
    "deprecation-policy": "## Deprecation Policy (`deprecation-policy`)",
    "roadmap": "## Roadmap (`roadmap`)",
    "branch-naming": "## Branch Naming Convention (`branch-naming`)",
    "conventional-commits": "## Conventional Commits (`conventional-commits`)",
    "pre-commit-hooks": "## Pre-commit Hooks (`pre-commit-hooks`)",
    "error-handling": "## Error Handling Standards (`error-handling`)",
}


@pytest.fixture(scope="module")
def principles_doc():
    return generate_principles_content(
        "Demo", get_education_only_principles(ENTERPRISE_PRESET["principles"]))


class TestPrinciplesDoc:
    def test_starts_with_a_template_notice_line(self, principles_doc):
        assert "TEMPLATE NOTICE:" in principles_doc.splitlines()[0]

    def test_one_section_per_principle_in_the_presets_order(self, principles_doc):
        headings = [line for line in principles_doc.splitlines() if line.startswith("## ")]
        expected = get_education_only_principles(ENTERPRISE_PRESET["principles"])
        assert headings == [PINNED_HEADINGS[pid] for pid in expected]

    def test_headings_are_pinned_for_every_education_only_principle(self):
        assert set(PINNED_HEADINGS) == set(EDUCATION_ONLY_PRINCIPLES)
        for pid, heading in PINNED_HEADINGS.items():
            assert heading in generate_principles_content("Demo", [pid])

    def test_each_section_has_why_what_risk_and_the_prompt(self, principles_doc):
        assert PRINCIPLE_SECTION_PROMPT == PROMPT
        sections = principles_doc.split("\n## ")[1:]
        assert len(sections) == len(EDUCATION_ONLY_PRINCIPLES)
        for section in sections:
            pid = re.search(r"\(`([a-z0-9-]+)`\)", section.splitlines()[0]).group(1)
            principle = ALL_PRINCIPLES[pid]
            assert f"**Why it matters:** {principle['why']}" in section
            assert f"**What it is:** {principle['what']}" in section
            assert f"**Risk without it:** {principle['risk']}" in section
            assert section.count(PROMPT) == 1, pid

    def test_the_full_education_text_is_not_copied(self, principles_doc):
        """It stays in PFT (`--show-principle`), so the prompts aren't buried."""
        assert "LEARNING:" not in principles_doc
        for pid in EDUCATION_ONLY_PRINCIPLES:
            longest = max(ALL_EDUCATION[pid].splitlines(), key=len)
            assert longest not in principles_doc, pid
        assert len(principles_doc.splitlines()) < 12 * len(EDUCATION_ONLY_PRINCIPLES)
        assert "--show-principle" in principles_doc

    def test_compliance_section_carries_the_disclaimer(self, principles_doc):
        from core.utils import COMPLIANCE_DISCLAIMER
        section = principles_doc.split(PINNED_HEADINGS["compliance-policy"])[1].split("\n## ")[0]
        assert COMPLIANCE_DISCLAIMER in section
        assert principles_doc.count(COMPLIANCE_DISCLAIMER) == 1

    def test_one_disclaimer_covers_every_section(self, principles_doc):
        from core.templates.onboarding import PRINCIPLES_DISCLAIMER
        assert "describes a practice" in PRINCIPLES_DISCLAIMER
        assert "says nothing about whether" in PRINCIPLES_DISCLAIMER
        assert "follows that practice or meets any law or standard" in " ".join(
            PRINCIPLES_DISCLAIMER.split())
        assert principles_doc.count(PRINCIPLES_DISCLAIMER) == 1
        assert principles_doc.index(PRINCIPLES_DISCLAIMER) < principles_doc.index("\n## ")

    def test_it_does_not_claim_the_project_follows_the_principles(self, principles_doc):
        from core.templates.onboarding import PRINCIPLES_DISCLAIMER
        from core.utils import COMPLIANCE_DISCLAIMER
        # Every "In this project" line is still the prompt: nothing is answered for the project
        answers = [line for line in principles_doc.splitlines()
                   if line.startswith("**In this project:**")]
        assert answers == [f"**In this project:** {PROMPT}"] * len(EDUCATION_ONLY_PRINCIPLES)
        # Outside the two disclaimers and the prompts, no sentence states what the project
        # does or meets
        rest = principles_doc
        for allowed in (PRINCIPLES_DISCLAIMER, COMPLIANCE_DISCLAIMER, PROMPT):
            rest = rest.replace(allowed, "")
        claim = re.compile(r"(?i)\b(this project|we|demo)\s+(follows?|meets?|compl(y|ies)|"
                           r"adheres?|is compliant|applies|uses|has)\b")
        assert claim.search(rest) is None, claim.search(rest).group(0)
        assert not re.search(r"(?i)\b(certified|compliant with|in compliance)\b", rest)
        # Declining a principle is offered as an answer, so the file doesn't push a claim
        assert "\"We don't\ndo this, because ...\" is a valid answer" in principles_doc

    def test_it_is_written_in_the_projects_own_terms(self, principles_doc):
        """Its readers are the project's, who may not have PFT or know what a preset is."""
        assert "principles chosen for **Demo** that produce no file" in principles_doc
        assert "preset" not in principles_doc.lower()
        assert "of their own" not in principles_doc
        assert "python generate_foundation.py" not in principles_doc
        assert "run the generator" not in principles_doc
        flat = " ".join(principles_doc.split())
        assert "(PFT), the tool that generated this page" in flat
        assert "its `--show-principle <id>` command" in flat

    def test_validator_reports_it_until_the_prompts_are_replaced(self, tmp_path, home):
        from validate_customization import scan_file
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--preset", "enterprise").returncode == 0
        doc = out / "docs" / "PRINCIPLES.md"

        findings = scan_file(doc)
        prompts = [f for f in findings if f.matched_text == PROMPT]
        assert len(prompts) == len(EDUCATION_ONLY_PRINCIPLES)
        assert any(f.pattern_type == "Template notice comment" for f in findings)

        # The command a user runs: reported, and --strict fails
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, str(ROOT / "validate_customization.py"), "--strict",
                            str(out / "docs")], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env)
        assert r.returncode == 1 and "PRINCIPLES.md" in r.stdout

        # One prompt left: still reported
        text = doc.read_text(encoding="utf-8")
        text = text[text.index("# Governance Principles"):]  # the notice deleted, as it asks
        doc.write_text(text.replace(PROMPT, "We do this in CI.", len(prompts) - 1),
                       encoding="utf-8")
        assert [f.matched_text for f in scan_file(doc)] == [PROMPT]

        # All answered: clean
        doc.write_text(text.replace(PROMPT, "We do this in CI."), encoding="utf-8")
        assert scan_file(doc) == []


# ---------------------------------------------------------------- 4. --show-principle

class TestShowPrinciple:
    def test_prints_the_full_education_text_and_exits(self, tmp_path, home):
        r = run("--show-principle", "roadmap", home=home, cwd=tmp_path)
        assert r.returncode == 0, r.stderr
        principle = ALL_PRINCIPLES["roadmap"]
        for text in (principle["name"], principle["why"], principle["what"], principle["risk"],
                     ALL_EDUCATION["roadmap"].strip()):
            assert text in r.stdout
        assert "docs/PRINCIPLES.md" in r.stdout
        # A discovery command: no generation, no banner, nothing written
        assert "Building foundation" not in r.stdout
        assert list(tmp_path.iterdir()) == [home]
        assert not (home / ".project_foundation_logs").exists()

    def test_needs_no_project_arguments_and_ignores_generation_arguments(self, tmp_path, home):
        out = tmp_path / "out"
        r = run("--show-principle", "adr", "--preset", "enterprise", "--output-dir", str(out),
                home=home)
        assert r.returncode == 0
        assert "--include-adr" in r.stdout
        assert not out.exists()

    def test_accepts_any_letter_case(self, home):
        r = run("--show-principle", "Roadmap", home=home)
        assert r.returncode == 0 and ALL_PRINCIPLES["roadmap"]["why"] in r.stdout

    @pytest.mark.parametrize("bad", ["no-such-principle", "", "onboarding"])
    def test_unknown_id_is_a_clear_error(self, home, bad):
        """`onboarding` is a guide, not a principle."""
        r = run("--show-principle", bad, home=home)
        assert r.returncode == 2
        assert r.stdout == ""
        assert f"unknown principle '{bad}'" in r.stderr
        assert "python generate_foundation.py --list-principles" in r.stderr

    def test_every_principle_can_be_shown(self, capsys):
        import generate_foundation
        for pid in ALL_PRINCIPLES:
            assert generate_foundation.show_principle(pid) == 0
            out = capsys.readouterr().out
            assert ALL_EDUCATION[pid].strip() in out, pid
            assert "HOW IT REACHES A PROJECT" in out

    def test_says_how_each_kind_of_principle_reaches_a_project(self):
        import generate_foundation
        assert "core file" in generate_foundation.principle_delivery("readme")
        assert "--include-github-templates" in generate_foundation.principle_delivery("pr-template")
        education_only = generate_foundation.principle_delivery("accessibility")
        assert "docs/PRINCIPLES.md" in education_only and "enterprise" in education_only

    def test_security_says_the_enhanced_policy_replaces_its_file(self, home):
        """Strict, enterprise and --all write the enhanced SECURITY.md, not the basic one."""
        import generate_foundation
        text = " ".join(generate_foundation.principle_delivery("security").split())
        assert "the basic SECURITY.md, is written with --include-security" in text
        assert "Presets that list it: light, standard, strict, enterprise." in text
        assert ("When enhanced-security is also on, the enhanced policy replaces the basic "
                "file, and one SECURITY.md is written.") in text
        assert "with --include-enhanced-security, with --all, and in the presets strict and enterprise." in text
        # --all alone does not write the basic file, so the text must not say it does
        assert "with --all, or by a preset" not in text
        shown = " ".join(run("--show-principle", "security", home=home).stdout.split())
        assert text in shown
        # The other principles keep the plain wording
        assert "replaces" not in generate_foundation.principle_delivery("enhanced-security")

    def test_help_and_list_principles_name_it(self, home):
        help_text = run("--help", home=home).stdout
        assert "--show-principle ID" in help_text
        assert "python generate_foundation.py --show-principle roadmap" in help_text
        listing = run("--list-principles", home=home).stdout
        footer = listing.split("Total principles:", 1)[1]
        assert "--show-principle <id>" in footer and "docs/PRINCIPLES.md" in footer

    def test_output_has_no_lines_shaped_like_catalog_entries(self, home):
        """tests/test_release_integrity.py reads `    - id` lines as the catalog."""
        for pid in ("roadmap", "glossary", "readme"):
            out = run("--show-principle", pid, home=home).stdout
            assert re.findall(r"^    - ([a-z0-9-]+)", out, re.M) == []


# ---------------------------------------------------------------- 5. grouped education

FILE_PRINCIPLES_SHOWN_BY_ENTERPRISE = [
    "readme", "contributing", "license", "code-of-conduct", "issue-templates", "pr-template",
    "changelog", "enhanced-security", "secrets-detection", "adr", "ci-workflow", "glossary",
    "maintainers",
]


class TestGroupedEducation:
    def test_interactive_shows_each_principle_then_one_pause_and_one_question(self, tmp_path):
        generator = make_generator(tmp_path / "out", preset="enterprise")
        assert generator.is_interactive and not generator.is_quiet
        output, sleep, asked = run_generation(generator)

        group = output.split("PRINCIPLES THAT PRODUCE NO FILE (16)", 1)[1]
        group = group.split("Generated: docs/PRINCIPLES.md", 1)[0]
        for pid in EDUCATION_ONLY_PRINCIPLES:
            principle = ALL_PRINCIPLES[pid]
            assert f"PRINCIPLE: {principle['name']} ({pid})" in group
            for field in ("why", "what", "risk"):
                assert principle[field] in group, (pid, field)
        assert group.count("WHY IT MATTERS") == 16
        assert group.count("Generating template in 3 seconds") == 1
        assert "LEARNING:" not in group, "the full education text belongs to --show-principle"
        assert "--show-principle" in group

        # One pause and one question for the group, after one each for the 13 principles
        # that have a file.
        assert [call.args for call in sleep.call_args_list] == [(3,)] * 14
        assert asked.call_count == 14
        assert output.index("Error Handling Standards (error-handling)") < output.index(
            "Generated: docs/PRINCIPLES.md")

    def test_interactive_answer_other_than_yes_gets_the_reminder(self, tmp_path):
        generator = make_generator(tmp_path / "out", preset="enterprise")
        output, _, _ = run_generation(generator, answers="no")
        group = output.split("PRINCIPLES THAT PRODUCE NO FILE", 1)[1]
        assert "Remember: Templates must be customized!" in group.split(
            "Generated: docs/PRINCIPLES.md", 1)[0]

    def test_non_interactive_prints_one_line_per_principle_with_its_why(self, tmp_path):
        generator = make_generator(tmp_path / "out", "--non-interactive", "--accept-terms",
                                   preset="enterprise")
        output, sleep, asked = run_generation(generator)
        lines = output.splitlines()
        for pid in EDUCATION_ONLY_PRINCIPLES:
            principle = ALL_PRINCIPLES[pid]
            assert lines.count(f"  📖 {principle['name']}: {principle['why']}") == 1, pid
        assert sum(line.startswith("  📖 ") for line in lines) == 13 + 16
        sleep.assert_not_called()
        asked.assert_not_called()
        assert "PRINCIPLES THAT PRODUCE NO FILE" not in output

    def test_quiet_prints_no_education(self, tmp_path):
        generator = make_generator(tmp_path / "out", "--non-interactive", "--accept-terms",
                                   "--quiet", preset="enterprise")
        output, sleep, asked = run_generation(generator)
        assert "📖" not in output and "WHY IT MATTERS" not in output
        sleep.assert_not_called()
        asked.assert_not_called()
        assert (tmp_path / "out" / "docs" / "PRINCIPLES.md").exists()
        # Still recorded, for the scaffold manifest
        assert set(EDUCATION_ONLY_PRINCIPLES) <= generator.education_shown

    def test_planning_pass_shows_nothing_and_does_not_pause(self, tmp_path):
        generator = make_generator(tmp_path / "out", preset="enterprise")  # interactive
        out = io.StringIO()
        with patch("core.generator.time.sleep") as sleep, \
                patch("builtins.input") as asked, contextlib.redirect_stdout(out):
            planned = generator.planned_files()
        assert "docs/PRINCIPLES.md" in planned
        assert out.getvalue() == ""
        sleep.assert_not_called()
        asked.assert_not_called()
        assert generator.education_shown == set()
        assert not (tmp_path / "out").exists()

    def test_no_preset_shows_no_group_and_writes_no_file(self, tmp_path):
        generator = make_generator(tmp_path / "out", "--all")
        output, _, _ = run_generation(generator)
        assert "PRINCIPLES THAT PRODUCE NO FILE" not in output
        assert not (tmp_path / "out" / "docs" / "PRINCIPLES.md").exists()
        assert generator.education_shown.isdisjoint(EDUCATION_ONLY_PRINCIPLES)

    def test_group_is_not_shown_twice(self, tmp_path):
        generator = make_generator(tmp_path / "out", "--non-interactive", "--accept-terms",
                                   preset="enterprise")
        first, _, _ = run_generation(generator)
        second, _, _ = run_generation(generator)  # the same generator generates again
        assert first.count("📖") == 13 + 16
        assert "📖" not in second
        assert "Generated: docs/PRINCIPLES.md" in second

    def test_full_interactive_run_shows_exactly_one_grouped_block(self, tmp_path):
        """The whole path a user takes: agreement, intro, education, files, next steps."""
        out = tmp_path / "out"
        generator = make_generator(out, preset="enterprise")
        questions = []

        def answer(prompt=""):
            questions.append(prompt)
            return "yes"

        printed = io.StringIO()
        fake_home = tmp_path / "home"
        fake_home.mkdir()
        with patch("time.sleep") as sleep, patch("builtins.input", side_effect=answer), \
                patch("core.generator.Path.home", return_value=fake_home), \
                contextlib.redirect_stdout(printed):
            assert generator.run() is True
        output = printed.getvalue()

        assert "ETHICAL USE AGREEMENT" in output
        assert "EDUCATION FIRST, GENERATION SECOND" in output
        assert output.count("PRINCIPLES THAT PRODUCE NO FILE (16)") == 1
        assert output.count("PRINCIPLES THAT PRODUCE NO FILE") == 1
        assert output.count("Generated: docs/PRINCIPLES.md") == 1
        for pid in EDUCATION_ONLY_PRINCIPLES:
            assert output.count(f"PRINCIPLE: {ALL_PRINCIPLES[pid]['name']} ({pid})") == 1, pid
        # Order: agreement, intro, the block, its file, next steps
        marks = ["ETHICAL USE AGREEMENT", "EDUCATION FIRST, GENERATION SECOND",
                 "PRINCIPLES THAT PRODUCE NO FILE (16)", "Generated: docs/PRINCIPLES.md",
                 "FOUNDATION GENERATED"]
        positions = [output.index(mark) for mark in marks]
        assert positions == sorted(positions)
        # Two agreement questions, then one per file principle and one for the group
        assert len(questions) == 2 + 13 + 1
        assert questions[0].startswith("Do you understand and agree")
        assert questions[-1].startswith("Quick check: Will you customize this template?")
        # The planning pass (overwrite check) added no pause: 14 three-second pauses in all
        assert [c.args for c in sleep.call_args_list].count((3,)) == 14
        assert files_in(out) == sorted(ENTERPRISE)
        assert len(list((fake_home / ".project_foundation_logs").iterdir())) == 1


# ---------------------------------------------------------------- 6. records

class TestRecords:
    @pytest.fixture
    def enterprise_out(self, tmp_path, home):
        out = tmp_path / "out"
        r = generate(out, home, "--preset", "enterprise", "--include-manifest",
                     "--include-generation-log", "--log-format", "both")
        assert r.returncode == 0, r.stdout + r.stderr
        return out

    def test_manifest_principles_are_sorted_and_include_the_education_only_ones(
            self, enterprise_out):
        manifest = (enterprise_out / "SCAFFOLD_MANIFEST.md").read_text(encoding="utf-8")
        section = manifest.split("## Principles Applied", 1)[1].split("---", 1)[0]
        listed = re.findall(r"^- ([a-z0-9-]+)$", section, re.M)
        assert listed == sorted(FILE_PRINCIPLES_SHOWN_BY_ENTERPRISE + EDUCATION_ONLY_PRINCIPLES)

    def test_generator_passes_the_principles_sorted(self, tmp_path):
        """Sorted where the list is built, so the order doesn't depend on the template."""
        generator = make_generator(tmp_path / "out", "--non-interactive", "--accept-terms",
                                   "--quiet", "--include-manifest", preset="enterprise")
        with patch("core.generator.generate_scaffold_manifest_content",
                   return_value="x") as content:
            run_generation(generator)
        used = content.call_args.kwargs["principles_used"]
        assert used == sorted(used) and set(EDUCATION_ONLY_PRINCIPLES) <= set(used)

    def test_manifest_regenerate_command_needs_no_extra_flags(self, enterprise_out):
        """Glossary and maintainers come from the preset now, so the command doesn't repeat them."""
        manifest = (enterprise_out / "SCAFFOLD_MANIFEST.md").read_text(encoding="utf-8")
        assert ("python generate_foundation.py --preset enterprise --include-generation-log "
                "--include-manifest --output-dir ./temp-foundation") in manifest

    @pytest.mark.parametrize("record", ["FOUNDATION_NOTICE.md", "SCAFFOLD_MANIFEST.md",
                                        "GENERATION_LOG.md", "GENERATION_LOG.json"])
    def test_records_list_the_new_files(self, enterprise_out, record):
        text = (enterprise_out / record).read_text(encoding="utf-8")
        for path in ("docs/PRINCIPLES.md", "GLOSSARY.md", "MAINTAINERS.md"):
            assert path in text, f"{record} does not list {path}"

    def test_export_json_lists_the_new_files(self, tmp_path, home):
        import json
        r = generate(tmp_path / "out", home, "--quiet", "--preset", "enterprise", "--export-json")
        result = json.loads(r.stdout.split("--- JSON OUTPUT ---", 1)[1])
        assert {"docs/PRINCIPLES.md", "GLOSSARY.md", "MAINTAINERS.md"} <= set(
            result["files_generated"])


# ---------------------------------------------------------------- re-running over a project

class TestRerunOverExistingOutput:
    """ADR 0012, Decision 5: a project that re-runs a preset sees the new files."""

    def test_non_interactive_rerun_stops_and_names_the_file(self, tmp_path, home):
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--preset", "enterprise").returncode == 0
        doc = out / "docs" / "PRINCIPLES.md"
        doc.write_text("customized\n", encoding="utf-8")

        r = generate(out, home, "--preset", "enterprise")
        assert r.returncode == 1
        assert "would be overwritten" in r.stdout and "--force-overwrite" in r.stdout
        assert doc.read_text(encoding="utf-8") == "customized\n"

        r = generate(out, home, "--preset", "enterprise", "--force-overwrite")
        assert r.returncode == 0, r.stdout + r.stderr
        assert "TEMPLATE NOTICE:" in doc.read_text(encoding="utf-8")

    def test_only_the_principles_file_existing_is_enough_to_stop(self, tmp_path, home):
        out = tmp_path / "out"
        (out / "docs").mkdir(parents=True)
        (out / "docs" / "PRINCIPLES.md").write_text("ours\n", encoding="utf-8")
        r = generate(out, home, "--preset", "enterprise")
        assert r.returncode == 1
        assert "1 existing file(s) would be overwritten" in r.stdout
        assert "  - docs/PRINCIPLES.md" in r.stdout
        assert files_in(out) == ["docs/PRINCIPLES.md"]

    def test_a_project_generated_before_this_change_is_asked_about_its_old_files_only(
            self, tmp_path, home):
        """Strict's files are what enterprise wrote before; the three new files are new."""
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--preset", "strict").returncode == 0
        r = generate(out, home, "--preset", "enterprise")
        assert r.returncode == 1
        assert f"{len(STRICT)} existing file(s) would be overwritten" in r.stdout
        assert not (out / "docs" / "PRINCIPLES.md").exists()
        assert not (out / "GLOSSARY.md").exists()

    def test_interactive_rerun_asks_and_cancel_keeps_the_file(self, tmp_path):
        out = tmp_path / "out"
        run_generation(make_generator(out, "--non-interactive", "--accept-terms", "--quiet",
                                      preset="enterprise"))
        doc = out / "docs" / "PRINCIPLES.md"
        doc.write_text("customized\n", encoding="utf-8")

        generator = make_generator(out, preset="enterprise")  # interactive
        printed = io.StringIO()
        with patch("builtins.input", return_value="c") as asked, \
                patch("core.generator.time.sleep") as sleep, \
                contextlib.redirect_stdout(printed):
            assert generator.check_existing_files() is False
        assert asked.call_count == 1
        sleep.assert_not_called()
        assert "EXISTING FILES DETECTED" in printed.getvalue()
        assert f"overwrite {len(ENTERPRISE)} existing file(s)" in printed.getvalue()
        assert doc.read_text(encoding="utf-8") == "customized\n"

    def test_interactive_rerun_proceeds_when_confirmed(self, tmp_path):
        out = tmp_path / "out"
        run_generation(make_generator(out, "--non-interactive", "--accept-terms", "--quiet",
                                      preset="enterprise"))
        generator = make_generator(out, preset="enterprise")
        with patch("builtins.input", side_effect=["p", "y"]), \
                contextlib.redirect_stdout(io.StringIO()):
            assert generator.check_existing_files() is True


# ---------------------------------------------------------------- 7, 8, 10. documents

class TestDocuments:
    def test_semantic_versioning_classifies_a_preset_that_gains_files(self):
        text = (ROOT / "SEMANTIC_VERSIONING.md").read_text(encoding="utf-8")
        row = next(line for line in text.splitlines()
                   if line.startswith("| A preset gains files"))
        assert "| MINOR |" in row and "CHANGELOG" in row

    def test_changelog_lists_the_new_files_per_preset(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = text.split("## [Unreleased]", 1)[1].split("\n## [", 1)[0]
        for needle in ("docs/PRINCIPLES.md", "GLOSSARY.md", "MAINTAINERS.md", "--show-principle",
                       "enterprise", "minimal", "light", "standard", "strict"):
            assert needle in unreleased, needle

    @pytest.mark.parametrize("name", ["README.md", "CONTRIBUTING.md", "generate_foundation.py",
                                      "core/config.py", "CLAUDE.md"])
    def test_nothing_still_says_principles_do_not_reach_projects(self, name):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "planned for v3.8.0" not in text
        assert "generate the same files" not in text
        assert "generates the same files as strict" not in text

    def test_contributing_tells_new_principles_where_to_go(self):
        text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        section = text.split("## Adding New Principles", 1)[1].split("\n## ", 1)[0]
        assert "PRINCIPLE_ARGS" in section and "EDUCATION_ONLY_PRINCIPLES" in section

    def test_readme_documents_the_command_and_the_file(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        assert "--show-principle" in text and "docs/PRINCIPLES.md" in text
