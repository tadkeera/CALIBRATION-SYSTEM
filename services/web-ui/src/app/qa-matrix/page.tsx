"use client";

import React from "react";

const SAMPLE_LIMITS = [
  { test: "T02", metric: "flow_dev_pct", s1: "<= 2.0%", s2: "<= 2.5%", s3: "<= 1.0%", s4: "<= 3.0%", active: "<= 3.0%" },
  { test: "T04", metric: "gradient_dev_pct", s1: "<= 2.0%", s2: "<= 2.0%", s3: "<= 0.5%", s4: "<= 2.0%", active: "<= 2.0%" },
  { test: "T10", metric: "uv_r_squared", s1: ">= 0.9990", s2: ">= 0.9990", s3: ">= 0.9995", s4: ">= 0.9990", active: ">= 0.9990" },
  { test: "T20", metric: "sn_ratio", s1: ">= 10", s2: ">= 10", s3: ">= 10", s4: ">= 10", active: ">= 10" },
  { test: "T20", metric: "asymmetry_factor", s1: "<= 1.8", s2: "<= 1.8", s3: "<= 1.5", s4: "<= 1.8", active: "<= 1.8" },
  { test: "T20", metric: "plate_n", s1: ">= 2000", s2: ">= 2000", s3: ">= 2500", s4: ">= 2000", active: ">= 2000" },
  { test: "T20", metric: "rs", s1: ">= 2.0", s2: ">= 2.0", s3: ">= 2.0", s4: ">= 2.0", active: ">= 2.0" },
];

export default function QaMatrixPage() {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
      <h2 className="text-lg font-bold mb-1">مصفوفة حدود القبول متعددة المصادر (Multi-Source Acceptance Limit Matrix)</h2>
      <p className="text-sm text-slate-600 mb-4">
        مقارنة حدود الشركة المصنعة (S1)، دستور الأدوية الأمريكي USP (S2)، معيار ISO 17025 (S3)، والإجراء القياسي للمختبر SOP (S4).
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-sm border-collapse border border-slate-300">
          <thead className="bg-slate-100">
            <tr>
              <th className="border border-slate-300 p-2">الاختبار</th>
              <th className="border border-slate-300 p-2">المعامل</th>
              <th className="border border-slate-300 p-2">S1 (Vendor)</th>
              <th className="border border-slate-300 p-2">S2 (USP)</th>
              <th className="border border-slate-300 p-2">S3 (ISO)</th>
              <th className="border border-slate-300 p-2">S4 (SOP)</th>
              <th className="border border-slate-300 p-2 bg-teal-50">الحد المعتمد</th>
            </tr>
          </thead>
          <tbody>
            {SAMPLE_LIMITS.map((row, i) => (
              <tr key={i} className="text-center">
                <td className="border border-slate-300 p-2 font-mono font-bold">{row.test}</td>
                <td className="border border-slate-300 p-2 font-mono">{row.metric}</td>
                <td className="border border-slate-300 p-2">{row.s1}</td>
                <td className="border border-slate-300 p-2">{row.s2}</td>
                <td className="border border-slate-300 p-2">{row.s3}</td>
                <td className="border border-slate-300 p-2">{row.s4}</td>
                <td className="border border-slate-300 p-2 font-bold text-teal-800 bg-teal-50">{row.active}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
