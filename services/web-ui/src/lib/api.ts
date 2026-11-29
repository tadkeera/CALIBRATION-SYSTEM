const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export async function fetchProtocols() {
  const res = await fetch(`${API_BASE}/protocols`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load protocols");
  return res.json();
}

export async function fetchInstruments() {
  const res = await fetch(`${API_BASE}/instruments`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load instruments");
  return res.json();
}

export async function uploadChromatogram(instrumentCode: string, testCode: string, file: File) {
  const form = new FormData();
  form.append("instrument_code", instrumentCode);
  form.append("test_code", testCode);
  form.append("file", file);

  const res = await fetch(`${API_BASE}/runs/ingest-chromatogram`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
