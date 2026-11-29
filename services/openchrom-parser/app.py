"""
OpenChrom Vendor-Neutral Chromatography Parser Bridge
Converts proprietary or exported instrument data files (Shimadzu .lcd/.txt/.csv,
Agilent .ch/.csv, Waters .raw/.csv) into standardized time-signal arrays
with SHA-256 ALCOA+ integrity hashes.
"""
import hashlib
import os
import subprocess
from typing import Any, Dict, List
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(
    title="OpenChrom Vendor-Neutral Ingestion Service",
    version="1.0.0",
    description="Standardizes raw chromatography exports for ALCOA+ compliance.",
)


def _compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_tabular_chromatogram(raw_bytes: bytes) -> Dict[str, Any]:
    text = raw_bytes.decode("utf-8", errors="ignore")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    data_rows: List[List[float]] = []
    metadata: Dict[str, str] = {}
    for ln in lines:
        sep = "\t" if "\t" in ln else ("," if "," in ln else ";")
        parts = [p.strip() for p in ln.split(sep)]
        if len(parts) >= 2:
            try:
                t_val = float(parts[0])
                sig_val = float(parts[1])
                data_rows.append([t_val, sig_val])
            except ValueError:
                if len(parts) == 2 and not parts[0].replace(".", "").isdigit():
                    metadata[parts[0]] = parts[1]

    if len(data_rows) < 5:
        raise ValueError("Insufficient numeric time-signal points found in chromatogram file.")

    arr = np.array(data_rows, dtype=float)
    return {
        "metadata": metadata,
        "points_count": int(arr.shape[0]),
        "time_min": arr[:, 0].tolist(),
        "signal_mau": arr[:, 1].tolist(),
        "duration_min": float(arr[-1, 0] - arr[0, 0]),
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "online", "engine": "openchrom-bridge-1.0"}


@app.post("/parse")
async def parse_chromatogram(file: UploadFile = File(...)) -> Dict[str, Any]:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded instrument file is empty.")

    sha256_hash = _compute_sha256(raw_bytes)
    filename = file.filename or "unknown.dat"
    ext = os.path.splitext(filename)[1].lower()

    openchrom_cli = os.getenv("OPENCHROM_CLI_BIN", "/opt/openchrom/openchrom")
    if ext in {".lcd", ".ch", ".raw"} and os.path.exists(openchrom_cli):
        tmp_in = f"/tmp/{sha256_hash}{ext}"
        tmp_out = f"/tmp/{sha256_hash}.csv"
        with open(tmp_in, "wb") as f:
            f.write(raw_bytes)
        subprocess.run([openchrom_cli, "-nosplash", "-input", tmp_in, "-output", tmp_out], check=True)
        with open(tmp_out, "rb") as f:
            raw_bytes = f.read()

    try:
        parsed = _parse_tabular_chromatogram(raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "filename": filename,
        "extension": ext,
        "sha256": sha256_hash,
        "size_bytes": len(raw_bytes),
        **parsed,
    }
