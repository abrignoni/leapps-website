"""Tests for scripts/create_release_digest_draft.py. Run: python3 -m unittest discover -s scripts/tests"""
import io
import sys
import types
import unittest
from contextlib import redirect_stderr
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import create_release_digest_draft as digest  # noqa: E402

NOTES = """# Tool v1.2.0

## In short

- **Run again** any case from v1.1.0.

## What to run again

Artifacts whose rows can differ.

<details>
<summary>Show the list</summary>

Run the case again when one of these is true:

- The log names a file.

</details>

## All changes: safety, lost files and photos

- Security: files stay inside the report folder (reported by @someone); before, they could leave it.
- A run now says how many files it could not read; before, only the log did.
- One bad file no longer costs the rows
  of the other files.

## Times in logs

- Clock readings were stored as UTC; they are now text.
- This covers three kinds of log.

## Values that were wrong and are right now

- Names sat beside another address.

## New artifacts

- Alarms and timers.
- These were tested on one phone.

## Reports

- The window is sharp on Windows.

## New Contributors

* @newperson made their first contribution in https://github.com/a/b/pull/1

**Full Changelog**: https://github.com/a/b/compare/1...2

## Which file to download

| Platform | File |
|---|---|
| macOS | `x.dmg` |

## First launch

The disk image is signed.
"""
URL = "https://github.com/a/b/releases/tag/v1.2.0"


def release(notes=NOTES):
    return {"tool": "Tool", "anchor": "releases#x", "tag": "v1.2.0", "name": "Tool v1.2.0",
            "notes": notes, "url": URL, "published": datetime(2026, 12, 29, tzinfo=timezone.utc)}


class ReleaseNotes(unittest.TestCase):
    def test_section_leads_with_security_then_new_and_leaves_output_problems_out(self):
        _, text = digest.render_notes(NOTES, False, URL)
        self.assertEqual(text, "\n\n".join([
            "- Security: files stay inside the report folder (reported by @someone).",
            "New artifacts",
            "- Alarms and timers.\n- These were tested on one phone.",
            "Also in this release",
            "- A run now says how many files it could not read.",
            "Reports",
            "- The window is sharp on Windows.",
            f"Plus more in the full release notes: {URL}",
            "A warm welcome to our first-time contributor @newperson!"]))

    def test_html_links_to_the_full_notes(self):
        self.assertIn(f'<a href="{URL}"', digest.render_notes(NOTES, False, URL)[0])

    def test_notes_with_only_output_problems_still_point_to_the_full_notes(self):
        _, text = digest.render_notes("- Fixed a wrong time.\n", False, URL)
        self.assertEqual(text, f"See the full release notes: {URL}")

    def test_plain_notes_are_unchanged(self):
        _, text = digest.render_notes("- One.\n- Two.\n", False, URL)
        self.assertEqual(text, "- One.\n- Two.")

    def test_current_mode_shows_the_security_item(self):
        _, text = digest.render_notes(NOTES, True, URL)
        self.assertEqual(text, "- Security: files stay inside the report folder (reported by @someone).")

    def test_items_under_a_security_heading_count_as_security(self):
        notes = "## New\n\n- One.\n\n## Security\n\n- Fixed a path that left the folder.\n"
        _, text = digest.render_notes(notes, False, URL)
        self.assertEqual(text, "- Security: Fixed a path that left the folder.\n\nNew\n\n- One.")
        self.assertEqual(digest.fallback_intro([release(notes)], "window"),
                         digest.FALLBACK_INTRO + digest.SECURITY_INTRO)

    def test_changes_in_a_table_point_to_the_full_notes(self):
        _, text = digest.render_notes("## Changes\n\n| A | B |\n|---|---|\n| x | y |\n", False, URL)
        self.assertEqual(text, f"See the full release notes: {URL}")

    def test_current_mode_with_nothing_left_points_to_the_full_notes(self):
        _, text = digest.render_notes("- Fixed a wrong time.\n", True, URL)
        self.assertEqual(text, f"See the full release notes: {URL}")


class Intro(unittest.TestCase):
    def intro(self, reply, notes=NOTES):
        create = mock.Mock(return_value=types.SimpleNamespace(
            stop_reason="end_turn", content=[types.SimpleNamespace(type="text", text=reply)]))
        client = types.SimpleNamespace(messages=types.SimpleNamespace(create=create))
        fake = types.SimpleNamespace(Anthropic=lambda: client)
        with mock.patch.dict(sys.modules, {"anthropic": fake}), redirect_stderr(io.StringIO()):
            result = digest.generate_intro([release(notes)])
        return result, create.call_args.kwargs["messages"][0]["content"]

    def test_model_never_sees_the_output_problems(self):
        reply = "Tool v1.2.0 is out with a security fix. Please update."
        result, prompt = self.intro(reply)
        self.assertEqual(result, reply)
        self.assertIn("Alarms and timers", prompt)
        for phrase in ("run again", "Run again", "no longer", "another address", "as UTC"):
            self.assertNotIn(phrase, prompt)

    def test_an_intro_about_wrong_output_is_replaced(self):
        result, _ = self.intro("Some artifacts showed a wrong value.")
        self.assertEqual(result, digest.FALLBACK_INTRO + digest.SECURITY_INTRO)

    def test_fallback_claims_a_security_fix_only_when_there_is_one(self):
        self.assertEqual(digest.fallback_intro([release("- One.\n")], "window"), digest.FALLBACK_INTRO)


if __name__ == "__main__":
    unittest.main()
