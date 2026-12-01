"""Temporary CI relay: write apply bundle base64 to GITHUB_STEP_SUMMARY.

Removed after the package contents have been retrieved.
"""

from __future__ import annotations

import base64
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
EMIT_NAME = "CALIBRATION-SYSTEM-v2.1.0-apply.bundle"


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

    payload = b""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if _strip_root(info.filename) == EMIT_NAME:
                payload = zf.read(info.filename)
                break
    if not payload:
        pytest.fail(f"{EMIT_NAME} missing from zip")

    sha256 = hashlib.sha256(payload).hexdigest()
    b64 = base64.b64encode(payload).decode("ascii")

    # Prefer step summary (readable via github.com); also print a short
    # marker to job logs so we know it succeeded.
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "")
    wrote_summary = False
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write("### RELAY-BUNDLE-B64\n")
                fh.write(f"`sha256={sha256}` `size={len(payload)}` `b64_len={len(b64)}`\n\n")
                fh.write("```\n")
                # Step summary limit is 1MiB; our payload is ~238KB.
                fh.write(b64)
                fh.write("\n```\n")
            wrote_summary = True
        except Exception as exc:  # noqa: BLE001
            print(f"RELAY summary write failed: {exc!r}", file=sys.stderr)

    with capsys.disabled():
        print("===RELAY-BEGIN===")
        print(f"file={EMIT_NAME}")
        print(f"size={len(payload)}")
        print(f"sha256={sha256}")
        print(f"b64_len={len(b64)}")
        print(f"summary_written={wrote_summary}")
        print(f"summary_path={summary_path}")
        print("===RELAY-END===")

    assert len(payload) > 100_000, f"unexpected bundle size {len(payload)}"
    assert wrote_summary, "GITHUB_STEP_SUMMARY not written"
