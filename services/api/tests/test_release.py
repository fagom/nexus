import subprocess
import sys

from nexus.settings import ROOT


def test_version_changelog_and_upgrade_notes_agree():
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "release" / "notes.py")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "## Upgrading" in done.stdout
