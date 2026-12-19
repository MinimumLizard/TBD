"""Layer 1, the raw archive: every fetched payload saved untouched, named by its SHA-256 fingerprint.

Two implementations with the same behaviour:
    LocalRawStore  a folder on disk (development, tests, and the founders' own copies)
    S3RawStore     any S3-compatible bucket: Cloudflare R2 in production, Backblaze B2 for the second copy

Rules both enforce:
  * Content-addressed: the storage key is derived from the bytes, raw/<aa>/<sha256>.<ext>. The same content is
    stored once however many times it is fetched, and different content can never land on an existing key.
  * Write-once: an existing object is never rewritten. On R2 a bucket-lock rule enforces this as well
    (decision 0003); here the code simply never overwrites.
  * Verified reads: get() re-hashes what it returns and raises if the bytes don't match their name.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse


class IntegrityError(RuntimeError):
    """Stored bytes no longer match their fingerprint. Never ignore this."""


@dataclass(frozen=True)
class StoredObject:
    sha256: str
    bytes: int
    ext: str
    key: str


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sniff_ext(data: bytes, content_type: str | None = None) -> str:
    """Name a file by what it is, not by what its link claims (the PDMO's "PDF" links often serve .xls)."""
    head = data[:8]
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        return "xls"
    if head.startswith(b"PK\x03\x04"):
        return "zip"
    if head.startswith(b"PAR1"):
        return "parquet"
    if head.startswith(b"SQLite f"):
        return "sqlite"
    ctype = (content_type or "").lower()
    stripped = data.lstrip()[:1]
    if "json" in ctype or stripped in (b"{", b"["):
        return "json"
    if "html" in ctype or stripped == b"<":
        return "html"
    if "csv" in ctype:
        return "csv"
    if ctype.startswith("text/"):
        return "txt"
    return "bin"


def key_for(sha256: str, ext: str) -> str:
    return f"raw/{sha256[:2]}/{sha256}.{ext}"


class AlreadyExists(RuntimeError):
    """A named (non content-addressed) object already exists. Write-once: pick a new name."""


class RawStore(Protocol):
    def put(self, data: bytes, ext: str) -> StoredObject: ...
    def get(self, sha256: str, ext: str) -> bytes: ...
    def exists(self, sha256: str, ext: str) -> bool: ...
    def raw_keys(self) -> set[str]: ...
    def put_named(self, key: str, data: bytes) -> None: ...
    def get_named(self, key: str) -> bytes: ...
    def has_key(self, key: str) -> bool: ...


class LocalRawStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, sha256: str, ext: str) -> Path:
        return self.root / key_for(sha256, ext)

    def put(self, data: bytes, ext: str) -> StoredObject:
        digest = sha256_of(data)
        path = self._path(digest, ext)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + f".{os.getpid()}.part")
            tmp.write_bytes(data)
            os.replace(tmp, path)        # atomic: a crash never leaves a half-written object under its real name
        return StoredObject(digest, len(data), ext, key_for(digest, ext))

    def get(self, sha256: str, ext: str) -> bytes:
        data = self._path(sha256, ext).read_bytes()
        if sha256_of(data) != sha256:
            raise IntegrityError(f"{key_for(sha256, ext)}: stored bytes do not match their fingerprint")
        return data

    def exists(self, sha256: str, ext: str) -> bool:
        return self._path(sha256, ext).exists()

    def raw_keys(self) -> set[str]:
        """Every archived object's key (raw/<aa>/<sha256>.<ext>), half-written .part files left out."""
        base = self.root / "raw"
        if not base.exists():
            return set()
        return {p.relative_to(self.root).as_posix() for p in base.glob("*/*") if p.is_file()
                and not p.name.endswith(".part")}

    def has_key(self, key: str) -> bool:
        return (self.root / key).exists()

    def put_named(self, key: str, data: bytes) -> None:
        """Write-once object under an explicit name (database exports). Never overwrites."""
        path = self.root / key
        if path.exists():
            raise AlreadyExists(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + f".{os.getpid()}.part")
        tmp.write_bytes(data)
        os.replace(tmp, path)

    def get_named(self, key: str) -> bytes:
        return (self.root / key).read_bytes()


class S3RawStore:
    """Cloudflare R2 / Backblaze B2 / AWS S3 through the standard S3 API (boto3)."""

    def __init__(self, bucket: str, client):
        self.bucket = bucket
        self.client = client

    @classmethod
    def from_settings(cls, settings) -> "S3RawStore":
        import boto3

        client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            region_name="auto",
        )
        return cls(settings.s3_bucket, client)

    def exists(self, sha256: str, ext: str) -> bool:
        from botocore.exceptions import ClientError

        try:
            self.client.head_object(Bucket=self.bucket, Key=key_for(sha256, ext))
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def raw_keys(self) -> set[str]:
        """Every archived object's key, listed 1,000 at a time (one request per thousand, not one per object)."""
        keys: set[str] = set()
        for page in self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix="raw/"):
            keys.update(o["Key"] for o in page.get("Contents", []))
        return keys

    def has_key(self, key: str) -> bool:
        from botocore.exceptions import ClientError

        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def put_named(self, key: str, data: bytes) -> None:
        if self.has_key(key):
            raise AlreadyExists(key)
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, Metadata={"sha256": sha256_of(data)})

    def get_named(self, key: str) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def put(self, data: bytes, ext: str) -> StoredObject:
        digest = sha256_of(data)
        key = key_for(digest, ext)
        if not self.exists(digest, ext):
            self.client.put_object(Bucket=self.bucket, Key=key, Body=data, Metadata={"sha256": digest})
        return StoredObject(digest, len(data), ext, key)

    def get(self, sha256: str, ext: str) -> bytes:
        data = self.client.get_object(Bucket=self.bucket, Key=key_for(sha256, ext))["Body"].read()
        if sha256_of(data) != sha256:
            raise IntegrityError(f"{key_for(sha256, ext)}: stored bytes do not match their fingerprint")
        return data


def signing_region(endpoint_url: str | None) -> str:
    """The region to sign S3 requests with. Cloudflare R2 takes "auto". Backblaze B2 ties each account to one region,
    named in its endpoint (s3.us-west-004.backblazeb2.com), and its boto3 guide signs with that region."""
    host = urlparse(endpoint_url or "").hostname or ""
    m = re.fullmatch(r"s3\.([a-z0-9-]+)\.backblazeb2\.com", host)
    return m.group(1) if m else "auto"


def from_settings(settings, secondary: bool = False) -> RawStore:
    """The primary archive (RAW_STORE, Cloudflare R2), or with secondary=True the second copy (SECONDARY_STORE, B2)."""
    spec = settings.secondary_store if secondary else settings.raw_store
    if not spec:
        raise ValueError("SECONDARY_STORE is not set" if secondary else "RAW_STORE is not set")
    if spec.startswith("local:"):
        return LocalRawStore(spec.removeprefix("local:"))
    if spec == "s3":
        bucket = settings.secondary_s3_bucket if secondary else settings.s3_bucket
        if not bucket:
            raise ValueError("SECONDARY_S3_BUCKET is not set" if secondary else "S3_BUCKET is not set")
        if not secondary:
            return S3RawStore.from_settings(settings)
        import boto3

        client = boto3.client("s3", endpoint_url=settings.secondary_s3_endpoint_url,
                              aws_access_key_id=settings.secondary_s3_access_key_id,
                              aws_secret_access_key=settings.secondary_s3_secret_access_key,
                              region_name=signing_region(settings.secondary_s3_endpoint_url))
        return S3RawStore(settings.secondary_s3_bucket, client)
    raise ValueError(f"store must be 'local:<path>' or 's3', got {spec!r}")
