"""Deliberately unsafe fixture for local scanner validation; never production code."""

import subprocess


DEMO_PASSWORD = "fake-demo-password-not-a-secret"


def run_user_command(user_input: str) -> str:
    """Unsafe by design: demonstrates shell injection risk without being executed."""
    result = subprocess.run(user_input, shell=True, capture_output=True, text=True)
    return result.stdout


def database_password() -> str:
    """Unsafe by design: demonstrates a hard-coded credential pattern."""
    return DEMO_PASSWORD
