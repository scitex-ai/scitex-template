"""Check the email hook without contacting an SMTP server."""

import os
import subprocess
from pathlib import Path

HOOK = (
    Path(__file__).resolve().parents[2]
    / "templates/singularity/docs/to_claude/hooks/notification/notify_email.sh"
)


def test_email_hook_skips_smtp_when_recipient_is_unset(tmp_path):
    # Arrange
    python = tmp_path / "python3"
    python.write_text(
        '#!/bin/sh\nif [ "${1:-}" = "-c" ]; then cat >/dev/null; '
        'printf "%s\\n" idle_prompt; else exit 23; fi\n',
        encoding="utf-8",
    )
    python.chmod(0o755)
    env = {
        "PATH": f"{tmp_path}{os.pathsep}{os.defpath}",
        "SCITEX_EMAIL_PASSWORD": tmp_path.name,
    }
    # Act
    result = subprocess.run(
        ["bash", str(HOOK)],
        input='{"notification_type":"idle_prompt"}',
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    # Assert
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
