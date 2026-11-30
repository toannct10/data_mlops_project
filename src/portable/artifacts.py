"""Versioned model and data artifacts stored in S3.

The committed manifest is the source of truth: every file is identified by its
relative path, size and SHA256. Authentication uses the default AWS credential
chain (IAM role on EC2, a local profile on a workstation); no keys are read here.

    python -m src.portable.artifacts verify   --root DIR
    python -m src.portable.artifacts download --root DIR
    python -m src.portable.artifacts upload   --root DIR
    python -m src.portable.artifacts build-manifest --root DIR
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path, PurePosixPath

MANIFEST = Path(__file__).resolve().parents[2] / "config" / "portable" / "artifacts.json"
GROUPS = {
    "qwen": ("models/qwen_v3",),
    "phobert": ("models/phobert_absa",),
    "embeddings": ("models/embeddings",),
    "baseline": ("models/tfidf_logreg.joblib", "models/aspect_tfidf.joblib"),
    "data": ("data/foody",),
    "database": ("bootstrap/foody.dump",),
    "assets": ("app/assets",),
}
PART_SUFFIX = ".part"


class ArtifactError(RuntimeError):
    """Messages are safe to print: they name files and error categories only."""


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_relative(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
        raise ArtifactError("Unsafe path in manifest: " + value)
    return value


def load_manifest(path=MANIFEST, groups=None):
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    for row in manifest["files"]:
        safe_relative(row["path"])
    if groups:
        unknown = set(groups) - set(GROUPS)
        if unknown:
            raise ArtifactError("Unknown artifact group: " + ", ".join(sorted(unknown)))
        manifest["files"] = [r for r in manifest["files"] if r["group"] in groups]
    return manifest


def build_manifest(root, version):
    rows = []
    for group, sources in GROUPS.items():
        for source in sources:
            base = Path(root) / source
            found = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
            if not found:
                raise ArtifactError("Missing artifact source: " + source)
            for path in found:
                if path.name.endswith(PART_SUFFIX):
                    continue
                rows.append(
                    {
                        "group": group,
                        "path": path.relative_to(root).as_posix(),
                        "bytes": path.stat().st_size,
                        "sha256": file_sha256(path),
                    }
                )
    return {"version": version, "files": sorted(rows, key=lambda r: r["path"])}


def is_valid(root, row):
    path = Path(root) / row["path"]
    return (
        path.is_file()
        and path.stat().st_size == row["bytes"]
        and file_sha256(path) == row["sha256"]
    )


def verify(root, manifest):
    return [row["path"] for row in manifest["files"] if not is_valid(root, row)]


def error_category(error):
    # Network errors may carry response=None, so never assume it is a mapping.
    response = getattr(error, "response", None)
    details = response.get("Error", {}) if isinstance(response, dict) else {}
    return str(details.get("Code", "")) or type(error).__name__


def fetch(client, bucket, key, root, row, *, attempts=3, sleep=time.sleep):
    """Download beside the target, verify, then rename so partial files are never used."""
    target = Path(root) / row["path"]
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + PART_SUFFIX)
    reason = "unknown"
    for attempt in range(1, attempts + 1):
        try:
            client.download_file(bucket, key, str(partial))
            if partial.stat().st_size != row["bytes"]:
                reason = "size mismatch"
            elif file_sha256(partial) != row["sha256"]:
                reason = "checksum mismatch"
            else:
                os.replace(partial, target)
                return
        except Exception as error:
            reason = error_category(error)
        partial.unlink(missing_ok=True)
        if reason in {"404", "NoSuchKey", "NoSuchBucket", "403", "AccessDenied",
                      "NoCredentialsError"}:
            break  # retrying cannot fix a missing object or missing permission
        if attempt < attempts:
            sleep(2**attempt)
    raise ArtifactError(f"Download failed for {row['path']}: {reason}")


def download(root, manifest, client_factory, bucket, prefix, *, log=print, sleep=time.sleep):
    missing = [row for row in manifest["files"] if not is_valid(root, row)]
    reused = len(manifest["files"]) - len(missing)
    if missing:
        if not bucket:
            raise ArtifactError(
                f"{len(missing)} artifacts are missing or invalid and "
                "FOODY_ARTIFACT_BUCKET is not set. First: " + missing[0]["path"]
            )
        client = client_factory()
        for number, row in enumerate(missing, 1):
            log(f"[{number}/{len(missing)}] {row['path']} ({row['bytes']:,} bytes)")
            fetch(client, bucket, object_key(prefix, row), root, row, sleep=sleep)
    return {"status": "PASS", "downloaded": len(missing), "reused": reused}


def object_key(prefix, row):
    return f"{prefix.strip('/')}/{row['path']}"


def send(client, source, bucket, key, row, *, attempts=3, sleep=time.sleep, log=print):
    for attempt in range(1, attempts + 1):
        try:
            client.upload_file(
                str(source),
                bucket,
                key,
                ExtraArgs={"Metadata": {"sha256": row["sha256"]}, "ServerSideEncryption": "AES256"},
            )
            return
        except Exception as error:
            reason = error_category(error)
            log(f"attempt {attempt} failed for {row['path']}: {reason}: {str(error)[-200:]}")
            if attempt < attempts:
                sleep(2**attempt)
    raise ArtifactError(f"Upload failed for {row['path']}: {reason}")


def upload(root, manifest, client, bucket, prefix, *, log=print, sleep=time.sleep):
    """Upload only after local verification; skip objects that already match."""
    bad = verify(root, manifest)
    if bad:
        raise ArtifactError(
            f"Refusing upload: {len(bad)} local files differ from manifest: {bad[0]}"
        )
    sent = 0
    for row in manifest["files"]:
        key = object_key(prefix, row)
        try:
            head = client.head_object(Bucket=bucket, Key=key)
        except Exception as error:
            if error_category(error) not in {"404", "NoSuchKey", "NotFound"}:
                raise ArtifactError(
                    f"Cannot inspect {row['path']}: {error_category(error)}"
                ) from None
            head = None
        if (
            head
            and head["ContentLength"] == row["bytes"]
            and head.get("Metadata", {}).get("sha256") == row["sha256"]
        ):
            continue
        log(f"upload {row['path']} ({row['bytes']:,} bytes)")
        send(client, Path(root) / row["path"], bucket, key, row, sleep=sleep, log=log)
        sent += 1
    return {"status": "PASS", "uploaded": sent, "skipped": len(manifest["files"]) - sent}


def s3_client():
    import boto3
    from botocore.config import Config

    return boto3.Session(region_name=os.getenv("FOODY_ARTIFACT_REGION") or None).client(
        "s3",
        config=Config(retries={"max_attempts": 5, "mode": "standard"}, connect_timeout=10),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["verify", "download", "upload", "build-manifest"])
    parser.add_argument("--root", default=".", help="Folder holding models/, data/, bootstrap/")
    parser.add_argument("--manifest", default=str(MANIFEST))
    parser.add_argument("--group", action="append", help="Limit to a group; repeatable")
    parser.add_argument("--version", help="Artifact version (build-manifest only)")
    args = parser.parse_args(argv)
    bucket = os.getenv("FOODY_ARTIFACT_BUCKET", "").strip()
    prefix = os.getenv("FOODY_ARTIFACT_PREFIX", "").strip()
    try:
        if args.action == "build-manifest":
            if not args.version:
                raise ArtifactError("--version is required")
            result = build_manifest(args.root, args.version)
            Path(args.manifest).write_text(
                json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n"
            )
            summary = {"status": "PASS", "files": len(result["files"])}
        else:
            manifest = load_manifest(args.manifest, args.group)
            prefix = prefix or "foody/" + manifest["version"]
            if args.action == "verify":
                bad = verify(args.root, manifest)
                summary = {
                    "status": "FAIL" if bad else "PASS",
                    "checked": len(manifest["files"]),
                    "invalid": bad[:20],
                }
            elif args.action == "download":
                summary = download(args.root, manifest, s3_client, bucket, prefix)
            else:
                if not bucket:
                    raise ArtifactError("FOODY_ARTIFACT_BUCKET is not set")
                summary = upload(args.root, manifest, s3_client(), bucket, prefix)
    except ArtifactError as error:
        summary = {"status": "FAIL", "notice": str(error)}
    except Exception as error:
        summary = {"status": "FAIL", "notice": "S3 operation failed: " + error_category(error)}
    print(json.dumps(summary))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
