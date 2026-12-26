from datetime import date
from pathlib import Path

from data_generator.generate import generate

DAY = date(2026, 12, 25)


def read_files(root: Path) -> dict[str, bytes]:
    """Map each file's path to its exact content."""
    files = [p for p in root.rglob("*") if p.is_file()]
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in files}


def test_same_seed_gives_identical_files(tmp_path):
    generate(seed=42, day=DAY, root=tmp_path / "a")
    generate(seed=42, day=DAY, root=tmp_path / "b")
    first = read_files(tmp_path / "a")
    second = read_files(tmp_path / "b")
    assert len(first) == 4
    assert first == second


def test_different_seed_gives_different_files(tmp_path):
    generate(seed=42, day=DAY, root=tmp_path / "a")
    generate(seed=43, day=DAY, root=tmp_path / "b")
    assert read_files(tmp_path / "a") != read_files(tmp_path / "b")
