#!/usr/bin/env -S npx tsx
/**
 * Test runner for the Merkle directory-diff interview (TypeScript).
 *
 * Expects the candidate to export `buildTree` and `compareTrees` from a
 * module. By default it imports from `../../src/diff.ts` (relative to this
 * file), but you can override with the SOLUTION env var:
 *
 *   SOLUTION=/abs/path/to/my-diff.ts npx tsx runners/typescript/run.ts
 *
 * Run a single case with the CASE env var (matches by case directory name
 * prefix, e.g. CASE=03 or CASE=03-modified-nested).
 */

import { readdirSync, readFileSync, existsSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

type DiffKind = "added" | "removed" | "modified" | "type_changed";
type Diff = { path: string; kind: DiffKind };

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "..", "..");
const testsDir = join(repoRoot, "tests");

const solutionPath = process.env.SOLUTION
  ? resolve(process.env.SOLUTION)
  : resolve(repoRoot, "src", "diff.ts");

if (!existsSync(solutionPath)) {
  console.error(`Solution module not found: ${solutionPath}`);
  console.error(
    `Create src/diff.ts (or pass SOLUTION=/path/to/your/file.ts) exporting buildTree and compareTrees.`,
  );
  process.exit(2);
}

const mod = await import(pathToFileURL(solutionPath).href);
const buildTree = mod.buildTree as (root: string) => Promise<unknown>;
const compareTrees = mod.compareTrees as (left: unknown, right: unknown) => Diff[];

if (typeof buildTree !== "function" || typeof compareTrees !== "function") {
  console.error(`${solutionPath} must export buildTree and compareTrees.`);
  process.exit(2);
}

const sortDiffs = (ds: Diff[]) =>
  [...ds]
    .map(({ path, kind }) => ({ path, kind }))
    .sort((a, b) => a.path.localeCompare(b.path) || a.kind.localeCompare(b.kind));

const caseFilter = process.env.CASE ?? "";
const allCases = readdirSync(testsDir)
  .filter((name) => !name.startsWith("."))
  .sort()
  .filter((name) => (caseFilter ? name.startsWith(caseFilter) : true));

if (allCases.length === 0) {
  console.error(`No test cases matched (CASE=${caseFilter || "<all>"}).`);
  process.exit(2);
}

let failed = 0;
for (const name of allCases) {
  const dir = join(testsDir, name);
  const expected: Diff[] = JSON.parse(
    readFileSync(join(dir, "expected.json"), "utf8"),
  );

  let actual: Diff[];
  try {
    const [left, right] = await Promise.all([
      buildTree(join(dir, "left")),
      buildTree(join(dir, "right")),
    ]);
    actual = sortDiffs(compareTrees(left, right));
  } catch (err) {
    console.log(`FAIL  ${name}`);
    console.log(`  threw: ${(err as Error).message}`);
    failed++;
    continue;
  }

  const expectedSorted = sortDiffs(expected);
  const ok = JSON.stringify(actual) === JSON.stringify(expectedSorted);
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}`);
  if (!ok) {
    console.log(`  expected: ${JSON.stringify(expectedSorted)}`);
    console.log(`  actual:   ${JSON.stringify(actual)}`);
    failed++;
  }
}

console.log(`\n${allCases.length - failed}/${allCases.length} passed`);
process.exit(failed === 0 ? 0 : 1);
