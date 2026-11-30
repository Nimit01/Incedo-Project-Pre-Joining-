"""Safe replacement draft for a deliberately vulnerable scanner fixture."""

import os
import subprocess


ALLOWED_COMMANDS = {"python-version": ["python", "--version"]}


def run_user_command(user_input: str) -> str:
    """Run only a named, allow-listed demo command without a shell."""
    arguments = ALLOWED_COMMANDS.get(user_input)
    if arguments is None:
        raise ValueError("unsupported demo command")
    result = subprocess.run(arguments, shell=False, capture_output=True, text=True, check=False)
    return result.stdout


def database_password() -> str:
    """Read the demo credential from the process environment."""
    return os.environ["APP_DEMO_PASSWORD"]
