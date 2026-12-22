<!-- AI-GUIDELINES:BEGIN -->

## AI Engineering Guidelines

Read `.agents/general.md` and `.agents/preferences.md` for every task. Then select the smallest matching context profile below. Do not read every installed companion by default. Precedence follows `.agents/general.md` §2: repository-local instructions win, then the `haikel-*` owner profile, then the other guidelines.

Follow every checklist below on every task, even before opening the files they cite, and check your diff against them before reporting the work as done.

### Core Checklist

These rules apply to every task. Each one summarizes a section of the installed
guidelines; open that section when the line is not enough. Repository-local
instructions still win (`.agents/general.md` §2).

- **Read-only unless asked.** Questions, reviews, plans, and diagnosis change no
  file. Change work touches only what the request needs and preserves unrelated
  work (`.agents/general.md` §3).
- **Find code with Trail-Code, run commands through RTK.** Install `trail` and
  `rtk` when missing, query the graft map before grepping, and prefix shell
  commands with `rtk` (`.agents/general.md` §4).
- **Smallest complete change.** No new dependency, helper, wrapper, or layer
  without a current need. "Every" and "all" mean an inventory of the whole
  scope, not a sample (`.agents/preferences.md` §1).
- **Formatter first, then rhythm.** Run the repository formatter, then add one
  blank line between execution phases. Keep an operation beside its error
  check, keep consecutive guards together, and never leave doubled blank lines
  or blank lines inside braces (`.agents/preferences.md` §2–3).
- **Vertical and keyed.** Expand calls, literals, and signatures with several
  meaningful parts to one item per line. Use keyed fields for domain state,
  dependencies, and results (`.agents/preferences.md` §2).
- **No comment unless critical.** No narration, history, section banners, or
  commented-out code. A comment states why, in one or two lines
  (`.agents/preferences.md` §9).
- **Finish the experience.** UI work covers loading, empty, error, disabled,
  success, responsive, keyboard, and reduced-motion states, checked in the
  rendered page (`.agents/preferences.md` §1, §5).
- **Prove it.** Run the checks that match the change and report only proof you
  obtained, including failed and skipped checks (`.agents/general.md` §6–7).
- **No secrets anywhere.** Use placeholders such as `<DATABASE_URL>` in code,
  docs, fixtures, logs, and reports (`.agents/general.md` §8).
- **Git only as asked.** Commit when asked, as atomic Conventional Commits.
  Never push, merge, or deploy without explicit authorization. Run
  `trail check` before committing when the repository has `.trail/`
  (`.agents/general.md` §10).
- **Self-review before "done".** Re-read your whole diff against this checklist
  and any stack checklist below. Fix each miss, then report every item as pass,
  fixed, or not applicable (`.agents/general.md` §12).

### JavaScript and TypeScript Checklist

These rules summarize `.agents/guidelines/haikel-javascript-typescript.md`; open its
section when the line is not enough.

- **Formatter.** Use the repository's configuration. New projects use Prettier
  with 2 spaces, 80 columns, double quotes, semicolons, and
  `trailingComma: "all"`; Astro keeps Biome at 100 columns (§2).
- **Imports.** One sorted block: application alias, then third-party packages,
  then neighboring relative files. Use `import type` for type-only imports
  (§2).
- **Names.** `kebab-case` files with entity-first component names such as
  `order-form-dialog.tsx`, `PascalCase` types and components, `camelCase`
  values, and `UPPER_SNAKE_CASE` module constants. Declare components, hooks,
  services, and handlers as named `function` declarations (§2).
- **Component order.** Props and context, refs and local state, form, queries
  and mutations, effects, render guards, handlers, derived values, then
  `return`. No blank lines inside JSX (§2).
- **Sorted keys.** Alphabetize JSX props and object keys whose order carries no
  meaning; spread props go last (§2).
- **State ownership.** TanStack Query for server state, React Hook Form with
  Zod for nontrivial forms, TanStack Table for data tables, URL state for
  shareable filters, Zustand for shared client state, and no server state
  copied into a store (`.agents/preferences.md` §4).
- **Typed boundaries.** Parse external data with a schema at the boundary and
  infer types from it instead of casting (§3).
- **Verify.** Run the repository's format check, lint, type check, tests, and
  build (§8).

### Context profiles

- **Repository setup, documentation, planning, CI, or process:** `.agents/harness.md`.
- **JavaScript or TypeScript language/library work:** `.agents/guidelines/javascript-typescript.md` and `.agents/guidelines/haikel-javascript-typescript.md`.
- **Cross-cutting work:** use the union of only the affected profiles and state why each additional document is needed.

<!-- AI-GUIDELINES:END -->
