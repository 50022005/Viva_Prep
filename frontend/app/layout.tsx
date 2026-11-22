import "./globals.css";
import Link from "next/link";
import React from "react";

export const metadata = {
  title: "VivaPrep: Autonomous Viva Preparation System",
  description: "AI-grounded viva examination system testing code implementation understanding",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
        <header className="border-b border-slate-200 bg-white sticky top-0 z-50 shadow-sm">
          <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
            <Link href="/" className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white font-bold text-lg shadow-sm">
                V
              </span>
              <span className="font-bold text-xl tracking-tight text-slate-900">
                Viva<span className="text-indigo-600">Prep</span>
              </span>
            </Link>

            <nav className="flex items-center gap-6 text-sm font-medium text-slate-600">
              <Link href="/" className="hover:text-indigo-600 transition">
                New Project
              </Link>
              <Link href="/results" className="hover:text-indigo-600 transition">
                Evaluation Results
              </Link>
            </nav>
          </div>
        </header>

        <main className="flex-1 max-w-6xl w-full mx-auto p-4 md:p-8">
          {children}
        </main>

        <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
          VivaPrep &bull; Implementation Understanding System &bull; FAST-NUCES AI-4009
        </footer>
      </body>
    </html>
  );
}
