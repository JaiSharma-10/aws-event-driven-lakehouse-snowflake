from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
ENV_EXAMPLE = REPO_ROOT / ".env.example"


def test_env_example_exists():
    assert ENV_EXAMPLE.exists(), f"missing file: {ENV_EXAMPLE.name}"


def test_env_example_lines_are_key_value():
    for line in ENV_EXAMPLE.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        assert "=" in line, f"line without '=': {line}"
