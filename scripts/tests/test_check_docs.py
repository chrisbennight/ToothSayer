from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_docs  # noqa: E402


class MarkdownValidationTests(unittest.TestCase):
    def test_ignores_worktrees_and_build_output_and_rejects_fragile_links(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory).resolve()
            kept = root / "docs" / "kept.md"
            build_output = root / "firmware" / "build" / "generated.md"
            worktree = root / ".worktrees" / "other" / "README.md"
            target = root / "README.md"

            for path in [kept, build_output, target, worktree]:
                path.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Readme\n", encoding="utf-8")
            kept.write_text("[ok](../README.md) [bad](../README.md:12)\n", encoding="utf-8")
            build_output.write_text("[missing](nowhere.md)\n", encoding="utf-8")
            worktree.write_text("[missing](nowhere.md)\n", encoding="utf-8")

            self.assertEqual(check_docs.markdown_files(root), [target, kept])
            previous = check_docs.ROOT
            try:
                check_docs.ROOT = root
                self.assertEqual(
                    check_docs.validate(kept),
                    ["docs/kept.md: fragile line-number link: ../README.md:12"],
                )
            finally:
                check_docs.ROOT = previous

    def test_reports_missing_files_and_links_outside_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory).resolve()
            path = root / "README.md"
            path.write_text(
                "[gone](docs/missing.md) [outside](../elsewhere.md) [web](https://example.com)\n",
                encoding="utf-8",
            )
            previous = check_docs.ROOT
            try:
                check_docs.ROOT = root
                self.assertEqual(
                    check_docs.validate(path),
                    [
                        "README.md: missing local link target: docs/missing.md",
                        "README.md: link escapes repository: ../elsewhere.md",
                    ],
                )
            finally:
                check_docs.ROOT = previous

    def test_ignores_link_titles_and_checks_reference_definitions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory).resolve()
            (root / "docs").mkdir()
            (root / "docs" / "present.md").write_text("# Present\n", encoding="utf-8")
            path = root / "README.md"
            path.write_text(
                '[titled](docs/present.md "A title") '
                "[angled](<docs/present.md> 'Another title') "
                '[titled missing](docs/absent.md "Title")\n'
                "\n"
                "[good]: docs/present.md \"Reference title\"\n"
                "[bad]: docs/gone.md\n"
                "[web]: https://example.com\n",
                encoding="utf-8",
            )
            previous = check_docs.ROOT
            try:
                check_docs.ROOT = root
                self.assertEqual(
                    check_docs.validate(path),
                    [
                        'README.md: missing local link target: docs/absent.md "Title"',
                        "README.md: missing local link target: docs/gone.md",
                    ],
                )
            finally:
                check_docs.ROOT = previous

    def test_checks_heading_links_and_json_examples(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory).resolve()
            path = root / "README.md"
            path.write_text(
                "# Setup\n## `tools.list`\n## Setup\n"
                "[valid](#toolslist) [duplicate](#setup-1) [bad](#removed)\n"
                '```json\n{"valid": true}\n```\n'
                '```json\n{"invalid": }\n```\n',
                encoding="utf-8",
            )
            previous = check_docs.ROOT
            try:
                check_docs.ROOT = root
                errors = check_docs.validate(path)
                self.assertEqual(len(errors), 2)
                self.assertTrue(any("invalid JSON example" in error for error in errors))
                self.assertTrue(any("missing heading anchor: #removed" in error for error in errors))
            finally:
                check_docs.ROOT = previous


if __name__ == "__main__":
    unittest.main()
