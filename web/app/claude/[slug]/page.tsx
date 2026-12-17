import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import Markdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { claudeGithub, claudeProjects } from "@/lib/claude";

export function generateStaticParams() {
  return claudeProjects.map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({ params }: PageProps<"/claude/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const p = claudeProjects.find((x) => x.slug === slug);
  return p ? { title: `${p.slug} · Claude code lab`, description: p.what } : {};
}

const md: Components = {
  table: ({ children }) => <div className="table-wrap"><table>{children}</table></div>,
  a: ({ href = "", children }) => <a href={href} target={href.startsWith("#") ? undefined : "_blank"} rel="noreferrer">{children}</a>,
};

// Longest fence inside the file + 1, so code that itself contains ``` still renders.
const fence = (s: string) => "`".repeat(Math.max(3, ...[...s.matchAll(/`{3,}/g)].map((m) => m[0].length + 1)));

export default async function ClaudeProjectPage({ params }: PageProps<"/claude/[slug]">) {
  const slug = (await params).slug;
  const i = claudeProjects.findIndex((x) => x.slug === slug);
  if (i < 0) notFound();
  const p = claudeProjects[i];
  const prev = claudeProjects[i - 1];
  const next = claudeProjects[i + 1];

  return (
    <main className="mx-auto max-w-4xl px-4 pb-16 sm:px-6">
      <header className="pt-10 sm:pt-14">
        <Link href="/claude/" className="text-sm font-bold text-accent">← Claude code lab · {p.area}</Link>
        <h1 className="mt-2 font-mono text-3xl font-bold tracking-tight sm:text-5xl">{p.slug}</h1>
        <p className="mt-3 text-lg text-muted sm:text-xl">{p.what}</p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <span className="klyro-corners bg-surface-2 px-3 py-1 text-sm font-semibold">💰 {p.cost}</span>
          <a href={claudeGithub(p.dir)} target="_blank" rel="noreferrer" className="press btn btn-outline">View on GitHub ↗</a>
        </div>
        {p.run !== "read only" && (
          <div className="card mt-6 overflow-x-auto p-4 font-mono text-[13px]">
            <span className="text-muted"># from claude/{p.dir.startsWith("hands-on") ? "hands-on" : p.dir}</span><br />{p.run}
          </div>
        )}
      </header>

      {p.readme && (
        <article className="card prose mt-10 p-6 sm:p-10">
          <Markdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]} components={md}>{p.readme}</Markdown>
        </article>
      )}

      <section className="mt-10 space-y-3">
        <div className="brand-rule" />
        <h2 className="mt-3 mb-2 text-2xl font-bold tracking-tight">Code</h2>
        {p.files.map((f, n) => (
          <details key={f.path} open={n === 0 && f.lang !== "markdown"} className="card group overflow-hidden">
            <summary className="cursor-pointer list-none px-5 py-3 font-mono text-[14px] font-semibold text-heading hover:text-accent">
              <span className="inline-block text-muted transition-transform group-open:rotate-90">›</span> {f.path}
            </summary>
            <div className="prose max-w-none border-t border-line px-5 pb-5">
              {f.lang === "markdown"
                ? <Markdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]} components={md}>{f.text}</Markdown>
                : <Markdown rehypePlugins={[rehypeHighlight]}>{`${fence(f.text)}${f.lang}\n${f.text}\n${fence(f.text)}`}</Markdown>}
            </div>
          </details>
        ))}
      </section>

      <nav className="mt-12 grid gap-3 sm:grid-cols-2">
        {prev ? (
          <Link href={`/claude/${prev.slug}/`} className="press card p-5">
            <span className="text-sm font-semibold text-accent">← Previous</span>
            <span className="mt-1 block font-mono font-semibold">{prev.slug}</span>
          </Link>
        ) : <span />}
        {next && (
          <Link href={`/claude/${next.slug}/`} className="press card p-5 text-right">
            <span className="text-sm font-semibold text-accent">Next →</span>
            <span className="mt-1 block font-mono font-semibold">{next.slug}</span>
          </Link>
        )}
      </nav>
    </main>
  );
}
