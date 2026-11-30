import json
from pathlib import Path

import pytest

from src.portable import artifacts as a

CONTENT = b"model-bytes"


class FakeError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class FakeS3:
    """Serves queued results: bytes are written to disk, exceptions are raised."""

    def __init__(self, *results):
        self.results = list(results)
        self.calls = 0

    def download_file(self, bucket, key, filename):
        self.calls += 1
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        Path(filename).write_bytes(result)


@pytest.fixture
def manifest(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(CONTENT)
    row = {
        "group": "qwen",
        "path": "models/m.bin",
        "bytes": len(CONTENT),
        "sha256": a.file_sha256(source),
    }
    return {"version": "v1", "files": [row]}


def run(tmp_path, manifest, client, bucket="b"):
    return a.download(
        tmp_path, manifest, lambda: client, bucket, "p",
        log=lambda _: None, sleep=lambda _: None,
    )


def test_downloads_then_reuses_without_calling_s3(tmp_path, manifest):
    assert run(tmp_path, manifest, FakeS3(CONTENT))["downloaded"] == 1
    untouched = FakeS3()
    assert run(tmp_path, manifest, untouched, bucket="")["reused"] == 1
    assert untouched.calls == 0


def test_corrupt_local_file_is_replaced(tmp_path, manifest):
    target = tmp_path / "models/m.bin"
    target.parent.mkdir()
    target.write_bytes(b"x" * len(CONTENT))
    assert run(tmp_path, manifest, FakeS3(CONTENT))["downloaded"] == 1
    assert target.read_bytes() == CONTENT


@pytest.mark.parametrize("bad", [b"short", b"y" * len(CONTENT), FakeError("SlowDown")])
def test_transient_failures_are_retried(tmp_path, manifest, bad):
    client = FakeS3(bad, CONTENT)
    assert run(tmp_path, manifest, client)["status"] == "PASS"
    assert client.calls == 2


def test_bad_download_never_reaches_the_target(tmp_path, manifest):
    with pytest.raises(a.ArtifactError, match="checksum mismatch"):
        run(tmp_path, manifest, FakeS3(*[b"y" * len(CONTENT)] * 3))
    assert list((tmp_path / "models").iterdir()) == []


def test_permission_error_fails_immediately(tmp_path, manifest):
    client = FakeS3(FakeError("AccessDenied"))
    with pytest.raises(a.ArtifactError, match="AccessDenied"):
        run(tmp_path, manifest, client)
    assert client.calls == 1


def test_missing_files_without_bucket_explain_the_setting(tmp_path, manifest):
    with pytest.raises(a.ArtifactError, match="FOODY_ARTIFACT_BUCKET"):
        run(tmp_path, manifest, FakeS3(), bucket="")


@pytest.mark.parametrize("path", ["../escape", "/etc/passwd", "C:/x", "a\\b"])
def test_unsafe_manifest_paths_are_rejected(path):
    with pytest.raises(a.ArtifactError):
        a.safe_relative(path)


def test_upload_refuses_modified_files(tmp_path, manifest):
    with pytest.raises(a.ArtifactError, match="Refusing upload"):
        a.upload(tmp_path, manifest, None, "b", "p")


def test_network_error_without_response_is_named():
    error = ConnectionError("reset")
    error.response = None
    assert a.error_category(error) == "ConnectionError"


def test_upload_retries_then_reports_the_file(tmp_path, manifest):
    (tmp_path / "models").mkdir()
    (tmp_path / "models/m.bin").write_bytes(CONTENT)

    class Broken:
        calls = 0

        def head_object(self, **_):
            raise FakeError("404")

        def upload_file(self, *_, **__):
            self.calls += 1
            raise ConnectionError("reset")

    client = Broken()
    with pytest.raises(a.ArtifactError, match="models/m.bin: ConnectionError"):
        a.upload(tmp_path, manifest, client, "b", "p", log=lambda _: None, sleep=lambda _: None)
    assert client.calls == 3


def test_committed_manifest_matches_the_pinned_model_manifest():
    pinned = json.loads((a.MANIFEST.parent / "model_manifest.json").read_text("utf-8"))
    rows = {r["path"]: r for r in a.load_manifest()["files"]}
    for model in pinned["files"]:
        assert rows[model["path"]]["sha256"] == model["sha256"], model["path"]
        assert rows[model["path"]]["bytes"] == model["bytes"], model["path"]
    assert {r["group"] for r in rows.values()} == set(a.GROUPS)
