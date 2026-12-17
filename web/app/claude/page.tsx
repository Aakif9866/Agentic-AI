import Link from "next/link";
import type { Metadata } from "next";
import { claudeAreas, claudeProjects } from "@/lib/claude";

export const metadata: Metadata = {
  title: "Claude code lab · Agentic AI Course",
  description: "Runnable projects from the Claude Certified Developer courses: Messages API, Agent SDK, Managed Agents, MCP, Claude Code.",
};

const free = (cost: string) => cost.startsWith("$0");

export default function ClaudeIndex() {
  return (
    <main className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
      <section className="pt-14 pb-10 sm:pt-20">
        <p className="text-sm font-bold uppercase tracking-wider text-accent">Companion · code only</p>
        <h1 className="mt-2 text-3xl font-bold leading-[1.08] tracking-[-0.03em] sm:text-5xl">Claude code lab</h1>
        <p className="mt-3 max-w-2xl text-lg text-muted">
          The runnable parts of the Claude Certified Developer courses, without the theory. {claudeProjects.length} projects,
          every one on current models and SDKs. Start with the <span className="font-semibold text-heading">$0</span> ones.
        </p>
        <div className="card mt-6 max-w-2xl p-4 font-mono text-[13px]">
          <span className="text-muted"># free offline check: fake API, zero calls</span><br />
          cd claude && uv run --project developer/06-expense-agent python fake_api_check.py
        </div>
      </section>

      <div className="space-y-12">
        {claudeAreas.map((area) => (
          <section key={area}>
            <div className="brand-rule" />
            <h2 className="mt-3 mb-5 text-2xl font-bold tracking-tight">{area}</h2>
            <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {claudeProjects.filter((p) => p.area === area).map((p) => (
                <li key={p.slug}>
                  <Link href={`/claude/${p.slug}/`} className="press card flex h-full flex-col p-5">
                    <span className="font-mono text-[13px] font-semibold text-accent">{p.slug}</span>
                    <span className="mt-2 flex-1 text-[15px] leading-snug text-heading">{p.what}</span>
                    <span className="mt-4 flex items-center justify-between gap-2 text-[12px]">
                      <span className={`klyro-corners px-2 py-0.5 font-semibold ${free(p.cost) ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400" : "bg-amber-500/10 text-amber-700 dark:text-amber-400"}`}>
                        {p.cost}
                      </span>
                      <span className="text-muted">{p.files.length} files</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </main>
  );
}
