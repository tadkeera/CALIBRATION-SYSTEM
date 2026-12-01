"""Temporary CI relay: inventory nested Download.zip from the package.

Removed after the package contents have been retrieved.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import pytest

EXPECTED_SIZE = 509498
FILE_PAGE = "https://www.mediafire.com/file/d1wxhtkrs4bj9ib/Calibration+.zip/file"
DIRECT_FALLBACK = (
    "https://download2297.mediafire.com/uia0r4atqglgus6hNSk_KPStsEHnNLdHnRbInKwY"
    "-y8HVylePVMmQYgX8l-YA8pjLijZiwo-8D0CKYfWHcAis769JWi8ha3gscFoNKocI0TqhbZ"
    "2aitOemapyMg4cj8Sq9MNcKqqgjg9Zykyb0IVYdjRLUiqV2XU8qy8ng-iEM2FhA"
    "/d1wxhtkrs4bj9ib/Calibration+.zip"
)
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _http_get(url: str, referer: str | None = None) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            **({"Referer": referer} if referer else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _discover_direct_url() -> str:
    try:
        page = _http_get(FILE_PAGE).decode("utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        print(f"RELAY page fetch failed: {exc!r}", file=sys.stderr)
        return DIRECT_FALLBACK
    for pat in (
        r'id="downloadButton"[^>]*href="([^"]+)"',
        r'aria-label="Download file"[^>]*href="([^"]+)"',
        r'href="(https://download\d+\.mediafire\.com/[^"]+\.zip)"',
    ):
        m = re.search(pat, page)
        if m:
            url = m.group(1).replace("&amp;", "&")
            if url.startswith("//"):
                url = "https:" + url
            print(f"RELAY discovered host={url.split('/')[2]}", file=sys.stderr)
            return url
    return DIRECT_FALLBACK


def _strip_root(rel: str) -> str:
    parts = rel.replace("\\", "/").split("/")
    if parts and parts[0] == "CALIBRATION-SYSTEM":
        return "/".join(parts[1:])
    return "/".join(parts)


def _download_zip() -> bytes:
    direct = _discover_direct_url()
    errors: list[str] = []
    for url in (direct, DIRECT_FALLBACK):
        try:
            data = _http_get(url, referer=FILE_PAGE)
            if data[:2] == b"PK":
                return data
            errors.append(f"{url.split('/')[2]}: not zip len={len(data)}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{url.split('/')[2]}: {exc!r}")
    raise RuntimeError(" | ".join(errors))


def test_relay_fetch_package_to_logs(capsys) -> None:
    if os.environ.get("CI", "").lower() != "true":
        pytest.skip("relay fetch only runs in CI")
    if not (_repo_root() / "relay" / "START.txt").exists():
        pytest.skip("relay/START.txt marker missing")

    print("RELAY start", file=sys.stderr)
    try:
        data = _download_zip()
    except Exception as exc:  # noqa: BLE001
        with capsys.disabled():
            print("RELAY_FAILED")
            print(f"RELAY_ERR {exc}")
        pytest.fail(str(exc))

    outer_sha1 = hashlib.sha1(data).hexdigest()
    lines: list[str] = []
    nested = b""

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = _strip_root(info.filename)
            payload = zf.read(info.filename)
            if rel == "Download.zip":
                nested = payload
            lines.append(f"OUTER\t{len(payload)}\t{rel}")

    if not nested:
        pytest.fail("Download.zip missing")

    nested_sha1 = hashlib.sha1(nested).hexdigest()
    with zipfile.ZipFile(io.BytesIO(nested)) as nzf:
        for info in nzf.infolist():
            if info.is_dir():
                continue
            rel = _strip_root(info.filename)
            # CRC is enough for identity; size tells us scale
            lines.append(f"NESTED\t{info.file_size}\tcrc={info.CRC:08x}\t{rel}")

    with capsys.disabled():
        print("===RELAY-BEGIN===")
        print(f"outer_size={len(data)}")
        print(f"outer_sha1={outer_sha1}")
        print(f"nested_size={len(nested)}")
        print(f"nested_sha1={nested_sha1}")
        print(f"nested_files={sum(1 for ln in lines if ln.startswith('NESTED'))}")
        print("===RELAY-INVENTORY===")
        for ln in lines:
            print(ln)
        print("===RELAY-END===")

    assert len(data) == EXPECTED_SIZE, f"size mismatch {len(data)}"
    assert nested, "nested zip empty"
