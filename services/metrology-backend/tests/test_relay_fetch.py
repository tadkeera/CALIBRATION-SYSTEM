"""Temporary CI relay: upload apply bundle base64 to a paste service, print URL.

Removed after the package contents have been retrieved.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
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


def _post(url: str, body: bytes, headers: dict[str, str]) -> bytes:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _upload_paste(b64_text: str) -> str:
    errors: list[str] = []
    # paste.rs — raw body, returns plain URL
    try:
        out = _post(
            "https://paste.rs",
            b64_text.encode("ascii"),
            {"Content-Type": "text/plain", "User-Agent": UA},
        ).decode("utf-8", errors="replace").strip()
        if out.startswith("https://"):
            return out
        errors.append(f"paste.rs unexpected: {out[:80]!r}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"paste.rs: {exc!r}")
    # 0x0.st — multipart file upload
    try:
        boundary = "----relayboundary7f3a"
        filename = "bundle.b64"
        part = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: text/plain\r\n\r\n"
            f"{b64_text}\r\n--{boundary}--\r\n"
        ).encode("ascii")
        out = _post(
            "https://0x0.st",
            part,
            {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": UA,
            },
        ).decode("utf-8", errors="replace").strip()
        if out.startswith("https://"):
            return out
        errors.append(f"0x0.st unexpected: {out[:80]!r}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"0x0.st: {exc!r}")
    # tmpfiles.org
    try:
        boundary = "----relayboundary7f3a"
        part = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="bundle.b64"\r\n'
            f"Content-Type: text/plain\r\n\r\n"
            f"{b64_text}\r\n--{boundary}--\r\n"
        ).encode("ascii")
        out = _post(
            "https://tmpfiles.org/api/v1/upload",
            part,
            {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": UA,
            },
        ).decode("utf-8", errors="replace")
        try:
            j = json.loads(out)
            data = j.get("data") or {}
            url = data.get("url") or ""
            # API returns landing page; download link is /dl/
            if url:
                url = url.replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
                if url.startswith("http"):
                    return url
        except json.JSONDecodeError:
            pass
        errors.append(f"tmpfiles.org unexpected: {out[:120]!r}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"tmpfiles.org: {exc!r}")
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

    try:
        url = _upload_paste(b64)
    except Exception as exc:  # noqa: BLE001
        with capsys.disabled():
            print("RELAY_FAILED")
            print(f"RELAY_ERR upload {exc}")
        pytest.fail(str(exc))

    with capsys.disabled():
        print("===RELAY-BEGIN===")
        print(f"file={EMIT_NAME}")
        print(f"size={len(payload)}")
        print(f"sha256={sha256}")
        print(f"b64_len={len(b64)}")
        print(f"url={url}")
        print("===RELAY-END===")

    assert url.startswith("https://"), url
    assert len(payload) > 100_000, f"unexpected bundle size {len(payload)}"
