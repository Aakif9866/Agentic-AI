import fs from "node:fs";
import path from "node:path";
import { REPO } from "./course";

// claude/README.md's project table is the single source of truth for the /claude pages.
const ROOT = path.join(process.cwd(), "..", "claude");

export type ClaudeFile = { path: string; lang: string; text: string };
export type ClaudeProject = {
  slug: string; dir: string; area: string; what: string; cost: string; run: string;
  readme: string; files: ClaudeFile[];
};

// Code and docs only. Never .env (secrets), never lockfiles or venvs.
const SKIP_DIR = new Set([".venv", "__pycache__", "node_modules", ".git"]);
const LANG: Record<string, string> = { ".py": "python", ".md": "markdown", ".json": "json", ".toml": "toml", ".txt": "text" };
const MAX_BYTES = 60_000;

function walk(dir: string, rel = ""): string[] {
  return fs.readdirSync(path.join(dir, rel), { withFileTypes: true }).flatMap((e) => {
    const p = path.join(rel, e.name);
    if (e.isDirectory()) return SKIP_DIR.has(e.name) ? [] : walk(dir, p);
    return [p];
  });
}

function filesOf(dir: string): { readme: string; files: ClaudeFile[] } {
  const abs = path.join(ROOT, dir);
  const all = walk(abs).filter((f) => !/(^|\/)\.env/.test(f) && !f.endsWith("uv.lock") && LANG[path.extname(f)])
    .filter((f) => fs.statSync(path.join(abs, f)).size <= MAX_BYTES).sort();
  const readme = all.includes("README.md") ? fs.readFileSync(path.join(abs, "README.md"), "utf8") : "";
  const files = all.filter((f) => f !== "README.md")
    .map((f) => ({ path: f, lang: LANG[path.extname(f)], text: fs.readFileSync(path.join(abs, f), "utf8") }));
  return { readme, files };
}

function load(): ClaudeProject[] {
  const md = fs.readFileSync(path.join(ROOT, "README.md"), "utf8");
  // | [slug](dir/) | area | what | cost | `run` |
  return [...md.matchAll(/^\| \[([\w-]+)\]\(([^)]+)\/\) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$/gm)]
    .map(([, slug, dir, area, what, cost, run]) => ({
      slug, dir, area: area.trim(), what: what.trim(), cost: cost.trim(), run: run.trim().replace(/^`|`$/g, ""),
      ...filesOf(dir),
    }));
}

export const claudeProjects = load();
export const claudeAreas = [...new Set(claudeProjects.map((p) => p.area))];
export const claudeGithub = (dir: string) => `${REPO}/tree/main/claude/${encodeURI(dir)}`;
