# Reading and editing a long spec, docs site or document

Use when `web_extract` returns a single section of a multi-page spec, or a page truncated to head and tail, and when a long Markdown document has to be revised in several places.

## Get the source, then search locally

1. Find the canonical source: the spec's repository, or the docs site's single-file dump (some sites, Hermes among them, publish `llms.txt` as an index and `llms-full.txt` as the whole set).
2. List the files through the GitHub contents API and download the raw files into the scratch directory:
   - `curl -sL https://api.github.com/repos/<owner>/<repo>/contents/` — JSON with `name`, `size`, `download_url` (append a path for a subdirectory)
   - `curl -sL <download_url>` per file, saved under the scratch directory
3. Print a heading index per file (`^#{1,2} `), then read only the sections you need: `python scripts/section.py <file> <section-number> [cap]`, run from this skill's directory.
4. For one long page, `web_extract` writes the full text to a cache file named in the truncation footer — grep that file for the exact flag, limit or keyword instead of paging through the head and tail.

## Verify before citing

- A flag or limit is verified only if it appears in the text you downloaded or in `--help` output. Search for the literal flag; if it is absent, mark it «проверить» in the deliverable.
- Search for the semantics as well as the flag: words like `timezone`, `missed`, `catch`, `timeout` surface rules that a flag list alone does not show.
- Keep the URL of the page or section for each fact; the spec's appendix carries them.

## Pitfalls

- Docs sites often render navigation client-side, so fetched HTML may hold no links to sibling pages. Go to the source repository instead of guessing URL patterns.
- A search-result snippet is not a source: open the page or the raw file before relying on a number from it.
- Keep downloads in the scratch directory; they are working copies, not project files.

## Editing a long document in place

1. Read the file, then build a list of `(old, new)` pairs of exact strings taken from what the file contains now — not from memory of what you wrote.
2. Print the match count for every pair. Apply all replacements in memory and write the file only when every count is 1, so a mismatch leaves the file untouched.
3. Report a mismatch by printing it. Do not signal it with `raise SystemExit` or another exception inside `execute_code`: the result can arrive as empty output with a success status, and the edit then looks like a silent no-op.
4. For a block that is hard to reproduce character for character (an ASCII diagram, a wide table), replace it through a regex over the whole block, or rebuild the block programmatically with fixed column widths.
5. After writing, grep every file of the package for the old term, name or number, so no stale copy survives in a second document.
