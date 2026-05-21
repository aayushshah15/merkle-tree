# TypeScript runner

Runs your `buildTree` and `compareTrees` against every fixture in
`../../tests/`.

## Setup

From the repo root:

```bash
python3 scripts/generate.py        # one-time: build the fixtures
cd runners/typescript
npm install
```

## Provide your solution

Create `src/diff.ts` (at the repo root, **not** in this folder) that exports:

```ts
export async function buildTree(root: string): Promise<Node>;
export function compareTrees(left: Node, right: Node): Diff[];
```

Then run:

```bash
npm test
```

You'll see one `PASS` / `FAIL` line per case and a final tally.

## Options

- `SOLUTION=/abs/path/to/file.ts npm test` — point the runner at a different
  module instead of `src/diff.ts`.
- `CASE=03 npm test` — run only cases whose directory name starts with `03`
  (e.g. `03-modified-nested`). Useful while iterating.

The runner sorts your output by `(path, kind)` before comparing, so you
don't need to sort inside `compareTrees` for the tests to pass — but the
problem statement asks you to anyway.
