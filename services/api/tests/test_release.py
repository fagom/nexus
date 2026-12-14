import subprocess
import sys

from nexus.settings import ROOT


def test_version_changelog_and_upgrade_notes_agree():
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "release" / "notes.py")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    notes = done.stdout
    for command in ("pg_dump", "git checkout v", "./nexus runtimes", "./nexus restart", "./nexus status", "pg_restore"):
        assert command in notes, f"the release notes lost '{command}'"
    assert notes.count("```") % 2 == 0, "a code block is cut off"
