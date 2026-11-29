import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CALIBRATION SYSTEM | AIQ & Metrology Platform",
  description: "ISO/IEC 17025 & 21 CFR Part 11 Analytical Instrument Qualification Platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body className="min-h-screen antialiased">
        <header className="bg-slate-900 text-white border-b border-slate-800 px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold tracking-wide">CALIBRATION SYSTEM — منصة المعايرة وتأهيل الأجهزة</h1>
            <p className="text-xs text-slate-300">ISO/IEC 17025 &bull; USP &lt;1058&gt; / &lt;621&gt; / &lt;857&gt; &bull; 21 CFR Part 11</p>
          </div>
          <nav className="flex gap-4 text-sm">
            <a href="/" className="hover:text-teal-300">لوحة الأجهزة</a>
            <a href="/qa-matrix" className="hover:text-teal-300">مصفوفة حدود القبول (QA)</a>
            <a href="/api/docs" target="_blank" className="hover:text-teal-300">واجهة API</a>
          </nav>
        </header>
        <main className="max-w-7xl mx-auto p-6">{children}</main>
      </body>
    </html>
  );
}
