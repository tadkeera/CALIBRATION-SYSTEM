"use client";

import React, { useState } from "react";
import { uploadChromatogram } from "@/lib/api";

const SAMPLE_UNITS = [
  { code: "QC-I-104", name: "Shimadzu HPLC2 LC-2050C / SPD-M40", category: "HPLC", protocol: "SHIMADZU-LC2050C-UV-CAL", status: "CALIBRATED" },
  { code: "QC-I-074", name: "Sartorius Analytical Balance ED224S", category: "BALANCE", protocol: "QC-105D-BALANCE", status: "CALIBRATED" },
  { code: "QC-I-029", name: "Bellingham & Stanley Polarimeter ADP220", category: "POLARIMETER", protocol: "QC-032D-POLARIMETER", status: "CALIBRATED" },
  { code: "QC-I-009", name: "Erweka Dissolution Tester DT70", category: "DISSOLUTION", protocol: "QC-011D-DISSOLUTION", status: "CALIBRATED" },
];

export default function DashboardPage() {
  const [selectedUnit, setSelectedUnit] = useState(SAMPLE_UNITS[0]);
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function handleIngest(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    try {
      const data = await uploadChromatogram(selectedUnit.code, "T20", file);
      setResult(data);
    } catch (err: any) {
      alert("خطأ أثناء معالجة ملف الكروماتوغرافيا: " + err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {SAMPLE_UNITS.map((unit) => (
          <button
            key={unit.code}
            onClick={() => setSelectedUnit(unit)}
            className={`text-right p-4 rounded-xl border transition ${
              selectedUnit.code === unit.code
                ? "bg-teal-900 text-white border-teal-700 shadow"
                : "bg-white text-slate-900 border-slate-200 hover:border-teal-500"
            }`}
          >
            <div className="flex justify-between items-center mb-1">
              <span className="text-xs font-mono opacity-80">{unit.code}</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-700 font-semibold">
                {unit.status}
              </span>
            </div>
            <div className="font-bold text-sm">{unit.name}</div>
            <div className="text-xs opacity-75 mt-1">{unit.protocol}</div>
          </button>
        ))}
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-lg font-bold mb-2">
          استيراد بيانات الكروماتوغرافيا الخام آلياً (ALCOA+ / OpenChrom Ingestion)
        </h2>
        <p className="text-sm text-slate-600 mb-4">
          الجهاز المحدد: <strong>{selectedUnit.name}</strong> ({selectedUnit.code}) — يتم حفظ الملف الأصلي في مخزن WORM غير القابل للتعديل وحساب S/N و Asymmetry و Plates و Resolution آلياً.
        </p>

        <form onSubmit={handleIngest} className="flex flex-wrap items-center gap-4">
          <input
            type="file"
            accept=".csv,.txt,.lcd,.ch,.raw"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="border border-slate-300 rounded-lg p-2 text-sm"
          />
          <button
            type="submit"
            disabled={!file || loading}
            className="bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white px-5 py-2.5 rounded-lg text-sm font-semibold"
          >
            {loading ? "جاري التحليل المترولوجي..." : "تشغيل المعايرة وحفظ السجل"}
          </button>
        </form>

        {result && (
          <div className="mt-6 p-4 rounded-lg bg-slate-50 border border-slate-200 text-sm space-y-2">
            <div className="flex justify-between items-center">
              <span className="font-bold">رقم التشغيل: {result.run_number}</span>
              <span className={`px-3 py-1 rounded font-bold text-white ${result.overall_verdict === "PASS" ? "bg-emerald-700" : "bg-red-700"}`}>
                {result.overall_verdict}
              </span>
            </div>
            <div>بصمة سلامة البيانات (SHA-256): <code className="text-xs">{result.raw_evidence_sha256}</code></div>
            <pre className="bg-slate-900 text-slate-100 p-3 rounded text-xs overflow-x-auto" dir="ltr">
              {JSON.stringify(result.computed_metrics_json, null, 2)}
            </pre>
            <a
              href={`/api/v1/runs/${result.run_number}/certificate.pdf?dispatch_signature=true`}
              target="_blank"
              className="inline-block mt-2 bg-slate-900 text-white px-4 py-2 rounded text-xs font-semibold"
            >
              تحميل شهادة المعايرة PDF وإرسالها للتوقيع الإلكتروني (Documenso)
            </a>
          </div>
        )}
      </section>
    </div>
  );
}
