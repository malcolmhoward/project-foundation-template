# foundation/generator.py
# Main generator class for Project Foundation Template

"""
EthicalFoundationGenerator - Main generator class with ethical safeguards and education.

This module contains the core generator logic extracted from setup_foundation_lite.py
for better modularity and testability.
"""

import json
import sys
import tempfile
import time
from datetime import date, datetime
from pathlib import Path

from core.utils import (
    SCRIPT_VERSION,
    OFFICIAL_REPO,
    EXPIRATION_DATE,
)
from core.config import generator_folder_error, is_generator_folder, preset_enabled_args
from core.presets import get_preset

from core.education import (
    LITE_PRINCIPLES,
    EDUCATION_CONTENT,
)

from core.ethics import (
    check_version_advisory,
    show_ethical_agreement,
)

from core.generation_log import write_generation_log

from core.templates import (
    # Core templates
    generate_readme_content,
    generate_contributing_content,
    generate_license_content,
    generate_gitignore_content,
    # Governance templates
    generate_code_of_conduct_content,
    generate_security_content,
    generate_changelog_content,
    # GitHub templates
    generate_bug_report_template,
    generate_feature_request_template,
    generate_pr_template_content,
    generate_ci_workflow_content,
    generate_pr_validation_workflow_content,
    # Advanced templates
    generate_enhanced_security_content,
    generate_pre_commit_config_content,
    generate_detect_secrets_script,
    generate_adr_readme_content,
    generate_adr_template_content,
    generate_first_adr_content,
    generate_ethics_notice_content,
    # Accessibility templates (v3.1.0)
    generate_glossary_content,
    generate_maintainers_content,
    generate_scaffold_manifest_content,
    generate_principles_content,
)


class EthicalFoundationGenerator:
    """Main generator class with ethical safeguards and education."""

    def __init__(self, args):
        self.args = args
        self.generated_files = []
        self.education_shown = set()
        self.start_time = datetime.now()
        self._planning = False

    @property
    def is_interactive(self) -> bool:
        """Check if running in interactive mode."""
        return not getattr(self.args, 'non_interactive', False)

    @property
    def is_quiet(self) -> bool:
        """Check if running in quiet mode."""
        return getattr(self.args, 'quiet', False)

    def run(self):
        """Main execution with ethical safeguards."""
        # Refuse the generator's own folder before anything else (#164). The command line
        # checks this too, to exit with code 2; this check covers code that uses the class
        # directly, as the other safeguards in run() do.
        if is_generator_folder(self.args.output_dir):
            print(generator_folder_error(), file=sys.stderr)
            return False

        # Check expiration
        if not self.check_version_advisory():
            return False

        # Show ethical agreement
        if not self.show_ethical_agreement():
            return False

        # Check for existing files before generation
        if not self.check_existing_files():
            return False

        # Educational intro
        self.show_educational_intro()

        # Generate foundations
        success = self.generate_foundation()

        # Log usage
        self.log_usage_locally(success)

        # v3.7.0: Generate generation log if requested
        if success:
            self.generate_generation_log()

        # Show next steps
        if success:
            self.show_next_steps()
            self.show_ci_notice()

        return success

    def show_ci_notice(self):
        """Warn that the generated CI workflow fails until configured.

        Printed in every mode, --quiet included: otherwise the first sign is a failing
        check after the first push.
        """
        if ".github/workflows/ci.yml" in self.generated_files:
            print("⚠️  .github/workflows/ci.yml fails until you replace its 'Run checks' step "
                  "with your build and test commands.")

    def check_version_advisory(self):
        """Advisory version check - warns but doesn't block.

        This is a thin wrapper around the standalone check_version_advisory
        function from core.ethics for backward compatibility.
        """
        return check_version_advisory(
            expiration_date=EXPIRATION_DATE,
            is_interactive=self.is_interactive,
            is_quiet=self.is_quiet
        )

    def show_ethical_agreement(self):
        """Display ethical use agreement and get acknowledgment.

        This is a thin wrapper around the standalone show_ethical_agreement
        function from core.ethics for backward compatibility.
        """
        return show_ethical_agreement(
            is_interactive=self.is_interactive,
            is_quiet=self.is_quiet
        )

    def planned_files(self) -> list:
        """Files this run will write, relative to the output directory.

        Runs the same generation code into a temporary directory, without education
        or output, so the list cannot drift from what generate_foundation writes.
        """
        output_dir = self.args.output_dir
        self._planning = True
        try:
            with tempfile.TemporaryDirectory() as tmp:
                self.args.output_dir = tmp
                self.generated_files = []
                # If generation fails here, the real run fails at the same point, so
                # the files written so far are still the right ones to check.
                self.generate_foundation()
                return list(dict.fromkeys(self.generated_files))  # once each, in order
        finally:
            self.args.output_dir = output_dir
            self.generated_files = []
            self._planning = False

    def check_existing_files(self):
        """Check for existing PFT-generated files and warn before overwriting.

        This safeguard prevents accidental loss of customizations made to
        previously generated files.

        Returns:
            True if generation should proceed, False to cancel
        """
        output_dir = Path(self.args.output_dir)

        if not output_dir.exists():
            return True  # No existing directory, safe to proceed

        # Only files this run will write: a repository's own CHANGELOG.md must not
        # block a run that does not generate one. Generation logs are not included,
        # because an existing log is appended to (core/generation_log.py).
        existing_files = [f for f in self.planned_files() if (output_dir / f).exists()]

        if not existing_files:
            return True  # Nothing would be overwritten

        # Force overwrite flag bypasses the check
        if getattr(self.args, 'force_overwrite', False):
            if not self.is_quiet:
                print(f"⚠️  Overwriting {len(existing_files)} existing file(s) (--force-overwrite)")
            return True

        # In non-interactive mode without force flag, refuse: nobody is there to
        # confirm, and overwriting would silently discard customizations.
        if not self.is_interactive:
            print(f"❌ {len(existing_files)} existing file(s) would be overwritten, "
                  "and non-interactive runs do not overwrite without confirmation:")
            for f in existing_files[:10]:
                print(f"  - {f}")
            if len(existing_files) > 10:
                print(f"  ... and {len(existing_files) - 10} more")
            print("   Re-run with --force-overwrite to replace them, or choose another --output-dir.")
            return False

        # Interactive mode: prompt user
        print(f"""
⚠️  EXISTING FILES DETECTED
{'='*60}

This run would overwrite {len(existing_files)} existing file(s):

""")
        for f in existing_files[:10]:  # Show first 10
            print(f"  - {f}")
        if len(existing_files) > 10:
            print(f"  ... and {len(existing_files) - 10} more")

        print("""

Regenerating will OVERWRITE these files. Any customizations you've
made to these files will be lost.

Options:
  [P] Proceed - Overwrite existing files
  [C] Cancel - Stop and preserve existing files

Tip: Use a different --output-dir to generate alongside existing files.
""")

        while True:
            try:
                choice = input("Your choice [p/C]: ").strip().lower()
                if choice in ("", "c"):
                    print("Generation cancelled. Existing files preserved.")
                    return False
                elif choice == "p":
                    confirm = input("Are you sure you want to overwrite? [y/N]: ").strip().lower()
                    if confirm == "y":
                        return True
                    print("Overwrite cancelled. Please choose again.")
                else:
                    print("Invalid choice. Please enter P or C.")
            except (EOFError, KeyboardInterrupt):
                print("\nCancelled.")
                return False

    def show_educational_intro(self):
        """Explain what we're doing and why."""
        if self.is_quiet:
            return

        if self.is_interactive:
            print("""
🎓 EDUCATION FIRST, GENERATION SECOND

This tool will:
1. EXPLAIN each governance principle
2. TEACH why it matters
3. SHOW what could go wrong without it
4. THEN generate a template

Remember: Understanding > Copy-Pasting

Let's build a thoughtful foundation for your project...

""")
            time.sleep(2)
        else:
            # Non-interactive: brief message
            print("🏗️  Generating project foundation (non-interactive mode)...\n")

    def educate_before_generating(self, principle: str):
        """Show education content before generating each component."""
        if self._planning or principle in self.education_shown:
            return  # Don't repeat education, or show it while planning

        self.education_shown.add(principle)

        info = LITE_PRINCIPLES[principle]
        education = EDUCATION_CONTENT.get(principle, "")

        if self.is_quiet:
            # Quiet mode: minimal output
            return

        if self.is_interactive:
            # Full interactive education experience
            print(f"""
{'='*70}
📖 PRINCIPLE: {info['name']}
{'='*70}

❓ WHY IT MATTERS:
{info['why']}

📋 WHAT IT DOES:
{info['what']}

⚠️  RISK WITHOUT IT:
{info['risk']}
{education}

Generating template in 3 seconds...
""")
            time.sleep(3)

            # Quiz to ensure understanding
            response = input("Quick check: Will you customize this template? (yes/no): ")
            if response.lower() != "yes":
                print("⚠️  Remember: Templates must be customized!\n")
        else:
            # Non-interactive: condensed output
            print(f"  📖 {info['name']}: {info['why']}")

    def educate_before_principles_file(self, principles: list):
        """Show the education-only principles together, before docs/PRINCIPLES.md is written.

        WHAT: The grouped form of educate_before_generating (ADR 0012, Decision 2).
              Interactive: each principle's WHY, WHAT and RISK, then one 3-second pause and
              one question. Non-interactive: one line per principle with its WHY. Quiet:
              nothing. The planning pass shows nothing and doesn't pause.
        WHY:  These principles share one file, so one pause and one question cover it; a
              pause and a question for each would add about a minute and sixteen prompts
              to an enterprise run. The longer education text is not shown here: it is
              what `--show-principle ID` prints.
        """
        if self._planning:
            return  # Don't show education, or record it, while planning

        new = [p for p in principles if p not in self.education_shown]
        # Recorded in every mode, quiet included, as educate_before_generating does: the
        # scaffold manifest lists the principles from this set.
        self.education_shown.update(new)
        if not new or self.is_quiet:
            return

        if self.is_interactive:
            print(f"""
{'='*70}
📖 PRINCIPLES THAT PRODUCE NO FILE ({len(new)})
{'='*70}

Your preset lists these principles. None of them produces a file,
so each gets a short section in docs/PRINCIPLES.md, where you say how your
project applies it, or why it doesn't.
""")
            for principle in new:
                info = LITE_PRINCIPLES[principle]
                print(f"""{'-'*70}
📖 PRINCIPLE: {info['name']} ({principle})

❓ WHY IT MATTERS:
{info['why']}

📋 WHAT IT DOES:
{info['what']}

⚠️  RISK WITHOUT IT:
{info['risk']}
""")
            print(f"""{'-'*70}
For the longer explanation of one of them, run:
  python generate_foundation.py --show-principle <id>

Generating template in 3 seconds...
""")
            time.sleep(3)

            # One question for the file, as each other template gets
            response = input("Quick check: Will you customize this template? (yes/no): ")
            if response.lower() != "yes":
                print("⚠️  Remember: Templates must be customized!\n")
        else:
            # Non-interactive: one condensed line each, as for the other principles
            for principle in new:
                info = LITE_PRINCIPLES[principle]
                print(f"  📖 {info['name']}: {info['why']}")

    def generate_foundation(self):
        """Generate the core foundation files with education."""
        output_dir = Path(self.args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if not self._planning:
            print(f"\n🏗️  Building foundation in: {output_dir.absolute()}\n")

        # Generate each component with education
        try:
            # README
            self.educate_before_generating("readme")
            self.generate_readme(output_dir)

            # CONTRIBUTING
            self.educate_before_generating("contributing")
            self.generate_contributing(output_dir)

            # LICENSE
            self.educate_before_generating("license")
            self.generate_license(output_dir)

            # Handle --all flag
            include_all = getattr(self.args, 'include_all', False)

            # CODE_OF_CONDUCT
            if self.args.include_coc or include_all:
                self.educate_before_generating("code-of-conduct")
                self.generate_code_of_conduct(output_dir)

            # SECURITY: the enhanced policy replaces the basic one, so write only one of them
            include_enhanced_security = (
                getattr(self.args, 'include_enhanced_security', False) or include_all)
            if self.args.include_security and not include_enhanced_security:
                self.educate_before_generating("security")
                self.generate_security(output_dir)

            # v2.3.0: GitHub templates (issue templates + PR template)
            if getattr(self.args, 'include_github_templates', False) or include_all:
                self.educate_before_generating("issue-templates")
                self.generate_issue_templates(output_dir)
                self.educate_before_generating("pr-template")
                self.generate_pr_template(output_dir)

            # v2.3.0: CHANGELOG
            if getattr(self.args, 'include_changelog', False) or include_all:
                self.educate_before_generating("changelog")
                self.generate_changelog(output_dir)

            # v2.4.0: Enhanced security
            if include_enhanced_security:
                self.educate_before_generating("enhanced-security")
                self.generate_enhanced_security(output_dir)

            # v2.4.0: Secrets detection
            if getattr(self.args, 'include_secrets_detection', False) or include_all:
                self.educate_before_generating("secrets-detection")
                self.generate_pre_commit_config(output_dir)

            # v2.5.0: ADR templates
            if getattr(self.args, 'include_adr', False) or include_all:
                self.educate_before_generating("adr")
                self.generate_adr_templates(output_dir)

            # v2.5.0: CI workflow
            if getattr(self.args, 'include_ci', False) or include_all:
                self.educate_before_generating("ci-workflow")
                self.generate_ci_workflow(output_dir)

            # v3.1.0: Accessibility features
            if getattr(self.args, 'include_glossary', False) or include_all:
                self.educate_before_generating("glossary")
                self.generate_glossary(output_dir)

            if getattr(self.args, 'include_maintainers', False) or include_all:
                self.educate_before_generating("maintainers")
                self.generate_maintainers(output_dir)

            # docs/PRINCIPLES.md: the preset's principles that produce no file
            # (ADR 0012). apply_preset_to_args sets the list, so a run without a preset,
            # --all included, writes no such file.
            education_only = getattr(self.args, 'education_only_principles', None) or []
            if education_only:
                self.educate_before_principles_file(education_only)
                self.generate_principles_file(output_dir, education_only)

            # .gitignore
            self.generate_gitignore(output_dir)

            # Scaffold manifest (with --include-manifest or --all) documents what was created
            if getattr(self.args, 'include_manifest', False) or include_all:
                self.generate_scaffold_manifest(output_dir)

            # Ethics notice in each file
            self.add_ethics_notice_to_files(output_dir)

            return True

        except Exception as e:
            if not self._planning:  # the real run reports it
                print(f"❌ Error during generation: {e}")
            return False

    def generate_readme(self, output_dir: Path):
        """Generate README with educational comments."""
        content = generate_readme_content(self.args.project_name, self.args.license)
        self.write_file(output_dir / "README.md", content)

    def generate_contributing(self, output_dir: Path):
        """Generate comprehensive CONTRIBUTING.md with educational elements."""
        content = generate_contributing_content(self.args.project_name)
        self.write_file(output_dir / "CONTRIBUTING.md", content)

    def generate_license(self, output_dir: Path):
        """Generate LICENSE file with explanation."""
        content = generate_license_content(self.args.license, self.args.author_name)
        self.write_file(output_dir / "LICENSE", content)

    def generate_code_of_conduct(self, output_dir: Path):
        """Generate CODE_OF_CONDUCT.md with context."""
        content = generate_code_of_conduct_content()
        self.write_file(output_dir / "CODE_OF_CONDUCT.md", content)

    def generate_security(self, output_dir: Path):
        """Generate SECURITY.md with educational content."""
        content = generate_security_content()
        self.write_file(output_dir / "SECURITY.md", content)

    def generate_gitignore(self, output_dir: Path):
        """Generate .gitignore without education (self-explanatory)."""
        content = generate_gitignore_content()
        self.write_file(output_dir / ".gitignore", content)

    # v2.3.0: Community governance templates

    def generate_issue_templates(self, output_dir: Path):
        """Generate GitHub issue templates (bug report and feature request)."""
        github_dir = output_dir / ".github" / "ISSUE_TEMPLATE"
        github_dir.mkdir(parents=True, exist_ok=True)

        self.write_file(github_dir / "bug_report.md", generate_bug_report_template())
        self.write_file(github_dir / "feature_request.md", generate_feature_request_template())

    def generate_pr_template(self, output_dir: Path):
        """Generate GitHub pull request template."""
        github_dir = output_dir / ".github"
        github_dir.mkdir(parents=True, exist_ok=True)

        self.write_file(github_dir / "PULL_REQUEST_TEMPLATE.md", generate_pr_template_content())

    def generate_changelog(self, output_dir: Path):
        """Generate CHANGELOG.md following Keep a Changelog format."""
        content = generate_changelog_content(self.args.project_name)
        self.write_file(output_dir / "CHANGELOG.md", content)

    # v2.4.0: Security features

    def generate_enhanced_security(self, output_dir: Path):
        """Generate comprehensive SECURITY.md with vulnerability reporting process."""
        # Claim automatic secrets detection only if the hook is generated in the same run
        include_secrets_detection = (getattr(self.args, 'include_secrets_detection', False)
                                     or getattr(self.args, 'include_all', False))
        content = generate_enhanced_security_content(self.args.project_name,
                                                     include_secrets_detection)
        self.write_file(output_dir / "SECURITY.md", content)

    def generate_pre_commit_config(self, output_dir: Path):
        """Generate pre-commit configuration with secrets detection."""
        # Create .pre-commit-config.yaml
        self.write_file(output_dir / ".pre-commit-config.yaml", generate_pre_commit_config_content())

        # Create hooks directory and detection script
        hooks_dir = output_dir / ".hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)

        hook_path = hooks_dir / "detect-secrets.sh"
        self.write_file(hook_path, generate_detect_secrets_script())

        # Make script executable on Unix
        try:
            import stat
            hook_path.chmod(hook_path.stat().st_mode | stat.S_IEXEC)
        except Exception:
            pass  # Windows doesn't need this

    # v2.5.0: Advanced governance

    def generate_adr_templates(self, output_dir: Path):
        """Generate Architecture Decision Record templates and index."""
        adr_dir = output_dir / "docs" / "adr"
        adr_dir.mkdir(parents=True, exist_ok=True)

        self.write_file(adr_dir / "README.md", generate_adr_readme_content(self.args.project_name))
        self.write_file(adr_dir / "template.md", generate_adr_template_content())
        self.write_file(adr_dir / "0001-record-architecture-decisions.md", generate_first_adr_content())

    def generate_ci_workflow(self, output_dir: Path):
        """Generate GitHub Actions CI workflow."""
        workflows_dir = output_dir / ".github" / "workflows"
        workflows_dir.mkdir(parents=True, exist_ok=True)

        self.write_file(workflows_dir / "ci.yml", generate_ci_workflow_content())
        self.write_file(workflows_dir / "pr-validation.yml", generate_pr_validation_workflow_content())

    # v3.1.0: Accessibility features

    def generate_glossary(self, output_dir: Path):
        """Generate GLOSSARY.md with project terminology definitions."""
        content = generate_glossary_content()
        self.write_file(output_dir / "GLOSSARY.md", content)

    def generate_maintainers(self, output_dir: Path):
        """Generate MAINTAINERS.md with maintainer information."""
        content = generate_maintainers_content(
            self.args.project_name,
            self.args.author_name
        )
        self.write_file(output_dir / "MAINTAINERS.md", content)

    def generate_principles_file(self, output_dir: Path, principles: list):
        """Generate docs/PRINCIPLES.md: a short section per education-only principle."""
        docs_dir = output_dir / "docs"
        docs_dir.mkdir(parents=True, exist_ok=True)

        content = generate_principles_content(self.args.project_name, principles)
        self.write_file(docs_dir / "PRINCIPLES.md", content)

    def generate_scaffold_manifest(self, output_dir: Path):
        """Generate SCAFFOLD_MANIFEST.md documenting what was scaffolded."""
        # Collect configuration info
        preset = getattr(self.args, 'preset', None)
        config = {
            "project_name": self.args.project_name,
            "author_name": self.args.author_name,
            "license": getattr(self.args, 'license', 'mit'),
            "preset": preset,
        }

        # The principles shown in this run: those whose file was generated, and those
        # written to docs/PRINCIPLES.md. Sorted, so the manifest lists them in the same
        # order on every run (a set has no fixed order).
        principles_used = sorted(self.education_shown)
        guides_used = []  # Will be populated when guide system is connected

        # Options that reproduce this run: the preset, plus the --include-* flags given
        # that the preset does not turn on (`--all` for include_all; the other flags
        # map to their dest names).
        preset_set = preset_enabled_args(get_preset(preset)) if preset else set()
        flags = ["--all" if name == "include_all" else "--" + name.replace("_", "-")
                 for name, value in sorted(vars(self.args).items())
                 if name.startswith("include_") and value is True and name not in preset_set]
        regenerate_args = " ".join(([f"--preset {preset}"] if preset else []) + flags)

        content = generate_scaffold_manifest_content(
            project_name=self.args.project_name,
            version=SCRIPT_VERSION,
            preset=preset,
            generated_files=self.generated_files,
            principles_used=principles_used,
            guides_used=guides_used,
            config=config,
            regenerate_args=regenerate_args
        )
        self.write_file(output_dir / "SCAFFOLD_MANIFEST.md", content)

    def add_ethics_notice_to_files(self, output_dir: Path):
        """Add ethics notice to a summary file."""
        content = generate_ethics_notice_content(self.generated_files)
        self.write_file(output_dir / "FOUNDATION_NOTICE.md", content)

    # v3.7.0: Generation log

    def generate_generation_log(self):
        """Generate GENERATION_LOG if requested via --include-generation-log.

        The generation log provides project-level transparency about which files
        were generated and when. It complements the usage logging safeguard
        defined in ETHICS.md#3-usage-logging.

        This method includes overwrite protection: if an existing generation log
        is detected, the user is prompted to append, overwrite, or cancel.
        """
        include_log = getattr(self.args, 'include_generation_log', False)

        if not include_log:
            return

        output_dir = Path(self.args.output_dir)
        log_format = getattr(self.args, 'log_format', 'md')
        log_to = getattr(self.args, 'log_to', None)
        force_overwrite = getattr(self.args, 'force_overwrite', False)

        # Filter out the generation log itself from the list
        files_to_log = [f for f in self.generated_files
                        if not f.startswith('GENERATION_LOG')]

        created_logs, success = write_generation_log(
            output_dir=output_dir,
            project_name=self.args.project_name,
            generated_files=files_to_log,
            log_format=log_format,
            log_to=log_to,
            interactive=self.is_interactive,
            force_overwrite=force_overwrite
        )

        if success:
            for log_file in created_logs:
                print(f"📋 Generated: {self._display_path(Path(log_file))}")

    def _display_path(self, filepath: Path) -> str:
        """Return the path to print for a written file (#161).

        A file inside the output directory is shown relative to it (`docs/adr/README.md`),
        so two files with the same name can be told apart. A file outside it, such as a
        generation log written with --log-to, is shown as given. (write_file records such
        a file by name only, but only the log can be written outside, and the log isn't
        listed in generated_files.)
        """
        try:
            return filepath.resolve().relative_to(Path(self.args.output_dir).resolve()).as_posix()
        except ValueError:
            return str(filepath)

    def write_file(self, filepath: Path, content: str):
        """Write file and track what was generated.

        Files are recorded by their path relative to the output directory (for example
        `.github/workflows/ci.yml`), so nested files are unambiguous in the generation log,
        the manifest and the ethics notice.
        """
        filepath.write_text(content, encoding='utf-8')
        try:
            recorded = filepath.resolve().relative_to(Path(self.args.output_dir).resolve()).as_posix()
        except ValueError:
            recorded = filepath.name
        self.generated_files.append(recorded)
        if not self._planning:
            print(f"✅ Generated: {self._display_path(filepath)}")

    def log_usage_locally(self, success: bool):
        """Log usage locally for accountability."""
        log_dir = Path.home() / ".project_foundation_logs"
        log_dir.mkdir(exist_ok=True)

        log_file = log_dir / f"usage_{date.today().isoformat()}.log"

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "version": SCRIPT_VERSION,
            "project_name": self.args.project_name,
            "success": success,
            "files_generated": len(self.generated_files),
            "ethics_acknowledged": True,
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "outdated": date.today() > EXPIRATION_DATE
        }

        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + "\n")

        if self.args.verbose:
            print(f"\n📝 Usage logged to: {log_file}")

    def show_next_steps(self):
        """Show what to do next with emphasis on customization."""
        print(f"""
{'='*70}
✅ FOUNDATION GENERATED - NOW THE REAL WORK BEGINS
{'='*70}

Your templates have been created in: {Path(self.args.output_dir).absolute()}

⚠️ THESE ARE NOT READY TO USE YET! You must:

1. 📝 CUSTOMIZE every template for your specific needs
   - Replace all [REPLACE] placeholders
   - Remove irrelevant sections
   - Add project-specific information

2. 🔍 REVIEW with appropriate professionals
   - Legal review for licenses and compliance
   - Security review for policies
   - Team review for contribution guidelines

3. 🚀 IMPLEMENT the actual practices
   - Don't just have documents - follow them
   - Set up mentioned processes
   - Train team members

4. 🔄 MAINTAIN these documents
   - Review quarterly
   - Update when practices change
   - Learn from incidents

5. 📚 KEEP LEARNING
   - These are basics - keep improving
   - Join communities
   - Share your experiences

Remember: Documentation without implementation is worse than no documentation.
It creates false confidence and legal liability.

QUESTIONS TO ASK YOURSELF:
- Do I understand WHY each file exists?
- Have I customized everything for my needs?
- Am I prepared to actually follow these practices?
- Do I have the processes to enforce these policies?

If you answered "no" to any of these, you're not ready to publish these files.

---

Thank you for using this tool ethically and thoughtfully.
Together, we can build better, safer software.

Learn more: {OFFICIAL_REPO}
""")
