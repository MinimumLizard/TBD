"""The legacy archive step (migration/legacy.py): every file of an old repo, archived in a pipeline, once."""
from __future__ import annotations

import subprocess

import pytest

from data_platform.migration import legacy

pytestmark = pytest.mark.db


def make_repo(path, n):
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    for i in range(n):
        (path / f"f{i}.txt").write_text(f"file {i}\n")
    subprocess.run(["git", "-C", str(path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
                   check=True)


def test_every_file_is_archived_once_even_across_pipeline_syncs(conn, store, tmp_path, monkeypatch):
    monkeypatch.setattr(legacy, "PIPELINE_SYNC", 4)            # several syncs inside one tree
    make_repo(tmp_path / "Old", 10)
    files: dict = {}
    assert legacy.archive_tree(conn, store, tmp_path / "Old", "CSE", "HEAD", files) == 10
    n = lambda: conn.execute("select count(*) n from ops.raw_fetches where source_id = 'legacy_cse'").fetchone()["n"]  # noqa: E731
    assert n() == 10 and len(files) == 10
    assert legacy.archive_tree(conn, store, tmp_path / "Old", "CSE", "HEAD", {}) == 10
    assert n() == 10                                            # a repeated migration adds nothing
    checks = legacy.check_baselines(conn, store, files)         # reads the archived bytes back
    assert all("archived" in c for c in checks.values())
