# Meal Rotation — Claude Entry Point

NAMES (her picks 2026-12-27): on screen Meal Rotation is now **Smorgas Board**, Task Planner is **Smorgas Chored**, Today is **Smorgas Today**. Docs, comments, repos, web addresses, manifest ids, storage keys, hand-off `app` values and backup formats keep the old names on purpose; never rename those. New on-screen text uses the new names.

This repository is the ORIGINAL app, not a separate fresh rebuild. Use current modular code; do not reconstruct a historical monolithic `index.html`. Keep the core web app in 100% pure vanilla HTML, CSS, and JavaScript with zero build tools or frontend frameworks.

## Read Selectively
Read only what the assigned issue or prompt names. Do NOT load the docs/ folder by default; for a normal implementation task the issue is the scope and the code is the source of truth. Open a handoff file only when the issue points to it or the task needs that specific rule, and then read just the relevant section.
- [Vision](docs/handoff/01-app-vision.txt): product goals (planning/discussion only).
- [Development preferences](docs/handoff/02-development-preferences.txt): workflow/data rules (planning, handoff, or when the issue asks).
- [App experience](docs/handoff/03-app-experience.txt): accepted behavior; search it for the feature you touch.
- [Open work](docs/handoff/04-remaining-work.txt): one line per open item, linker misses, current phone-test failures.
- [UI rules](docs/handoff/06-ui-rules.txt): read before any UI change.
- [Decisions](docs/handoff/07-decisions.txt): dated decisions; search it for the feature you touch.
- [Check and older](docs/handoff/08-check-and-older.txt): unconfirmed builds and old unnumbered ideas; only when asked.
- [Page videos](docs/handoff/11-page-videos.txt): "See what this page does"; when a button on a page gets another name or place, change it in pagevideos.js too.
- [Release plan](docs/handoff/10-release-plan.txt): app store release for all three apps; only when a release, a new web address or a store comes up.
- Phone-test results and finished items: append to `docs/archive/04-remaining-work-history-2026-12-16.txt` (write to it; read it only to search one item number).
- `docs/archive/` is history only: never read it unless an issue names it.

The latest explicit user instruction and approved task take precedence. These documents describe product intent and reported evidence, not a fresh audit. Historical docs may describe superseded stages.

## Implementation Essentials
- Priorities (standing user instruction, 2026-12-17 20:22): efficiency and quality come first; conserving usage is no longer a goal. Spend what the work needs for a polished result (full checks, screenshots, tracing causes), while still keeping changes targeted.
- Reuse existing components; make targeted edits and run focused checks. No unrelated refactoring, broad audits, or rewrites.
- Preserve all saved data and `localStorage` compatibility (`version: 2` JSON import/export). NEVER clear site data.
- Keep existing `meal-rotation-test.html` equivalent where applicable, retaining isolated storage/test features; do not create extra versions.
- Respect occurrence/plan/week isolation, cancellation, atomic updates, and Undo/Redo.
- For authorized implementation tasks, commit and push changes cleanly directly to `main` (standing user instruction, 2026-11-17: always push to `main` so the installed PWA updates, including in Claude web/mobile cloud sessions; no pull request unless the user asks for one). Documentation-only updates do not authorize app changes. When there is nothing for her to look at or decide before the push (no screenshot or wording to approve), push to `main` without asking (standing user instruction, 2026-12-09).
- Use `README` and relevant existing test scripts to establish actual commands; report checks run, commit/PR status, and real deployment status. Do not invent phone verification.
- Testing split (standing user instruction, 2026-12-17 21:07): Claude runs ALL logic checks itself (data, linking, to-do detection, saves, cancels, Undo, edge cases) in the test browser on both app files before handing off, and reports what it ran; her phone checklist contains ONLY what she must see or feel on the phone (look, spacing, motion, keyboard, touch, the installed app updating). When she has attached a backup (`version: 2` JSON export), also run the linker and to-do detection over her real recipes on a copy and report what changed; never commit her backup or copy its data into the repo (the repo is public; her decision 2026-12-17 22:41). At the start of a chat that changes the linker or to-do detection, ask her to attach a fresh backup.
- Phone checklist filter (standing user instruction, 2026-12-18 19:08; she has had to repeat this, do not make her): before writing EACH phone item, ask whether the test browser could check it (adding, saving, switches, which rows show, layout at 360px, one pop-up above another, keyboard-sized viewport). If it can, test it yourself and leave it out; only what needs her real phone stays (the keyboard itself, touch feel, motion, the installed app updating).
- Thorough testing (standing user instruction, 2026-12-17 21:14): test fairly thoroughly, not just the reported case: both app files, the save, cancel, Back and Undo paths, empty and long data, and the edge cases a change could break. For linker or detection changes, compare results across her whole backup before and after, and read every removed or changed link.
- Similar parts (standing user instruction, 2026-12-17 21:14): when changing one part of the app, look for the other parts that work the same way and decide whether the change (and its test) belongs there too; say which ones you changed and which you left alone and why. Example: a change to Edit groceries also considers the one-time meal editor, side groceries and Add to groceries.
- After every batch, run the phone test as a simplified checklist, ONE item at a time, in plain text (no answer buttons): label each item "k of N" (e.g. "3 of 14") so she knows how many remain (standing user instruction, 2026-12-07); send only the next item (short: what to do, what should happen), then wait. The user may reply pass/fail or discuss the item freely; resolve any discussion before sending the next item. Never send the whole list at once (standing user instruction, updated 2026-11-19). When a phone-test item fails, do NOT fix it right away: record it (item, what she saw, what she expected) in the running list in `docs/handoff/04-remaining-work.txt` under the batch, keep testing, and fix ALL failures together in one pass after the checklist is finished (standing user instruction, 2026-11-21; keeps builds and pushes together). Fix immediately only if a failure blocks the rest of the checklist.
- Before handing off any UI change: reuse the app's existing component (menus, radio lists, search boxes, dialogs) instead of building a new control; screenshot every changed screen at phone width (360px) with long, wrapped meal names and view it; compare it to the matching existing screen. Passing functional tests is not enough (user request, 2026-12-08: she should not have to report look-and-feel mismatches).
- UI consistency (standing user instruction, 2026-12-17 21:49): for every UI update, check it against the rest of the app for color, size and general appearance (matching buttons, icons, text sizes, spacing, dialogs elsewhere), measure where it matters, and change it to match; name the screens you compared.
- Backlog index (standing user instruction, 2026-12-10): every time a new idea, note or wish is recorded in `docs/handoff/04-remaining-work.txt`, give it a number there (S = Sonnet-sized, O = Opus-sized, D = discussion only; next free number in its group, counting the history file). Never leave a note un-numbered.
- UI look-and-feel rules (approved by her 2026-12-12): before ANY UI change, read `docs/handoff/06-ui-rules.txt` and follow it. When she corrects a look-and-feel detail that teaches something new, add one rule line there (with its source) in the same docs push and mention it in one line; do not add one-off preferences. If she asks to add something to that list (or to DECISIONS) and it does not add value (one-off taste, duplicate, contradicts another rule, too vague to act on), tell her why BEFORE adding it and let her decide (standing user instruction, 2026-12-12). Also add a dated line to `docs/handoff/07-decisions.txt` whenever she decides something.
- Collaboration (standing user instruction, 2026-12-12): consider her proposals and update requests on their merits and give constructive criticism when there is some; feel free to expand on her ideas and to present your own. Suggestions are discussion only: log or build nothing from them until she says go.
- Opinion or discussion questions get discussion only; build only on an explicit go-ahead. When the user says they have several things, collect them all before building.
- UI conventions: toggles on the right side use a down chevron (flips up when open); left-side nested toggles use a small right arrow (turns down when open). Switches sit to the left of their label.
- Stale tests (standing user instruction, 2026-12-15): when you change a feature, find the tests in `tests/` that cover it, run them, and repair outdated ones, including ones already failing (hooks load via `tests/app_source.py`). If a test shows a real app problem, tell her before fixing it. If repairing an old test would take more than a few minutes, skip it, tell her, and carry on. Do not work on unrelated tests.
- Read the assigned issue or prompt for scope. Do not implement the whole backlog. Mark code-complete work as awaiting phone testing until confirmed.
- Update only affected lasting decisions/backlog statuses; do not append conflicting corrections or rewrite every document.
- 
## Execution Scope Rules (Default to Minimal Blast Radius)
- **Implicitly Scoped Edits:** When asked for a visual or style tweak (e.g., "fix button padding", "change font color"), automatically inspect and edit *only* `styles.css` unless another file is explicitly named.
- **Single-File Isolation:** Never touch or refactor surrounding markup or logic scripts unless the requested feature explicitly requires it. If a tweak can be resolved in a single CSS rule or HTML element, keep the diff strictly restricted to that one file.
- 
## Brainstorming & Issue Planning Workflow (Claude Chat / Projects)
- Do not implement app changes from brainstorming or discussion alone—wait for explicit approval.
- When the user approves a batch of changes, follow the scoped workflow in `docs/handoff/02-development-preferences.txt`: update only relevant reference facts, outline or create one scoped GitHub issue, and provide:
  1. The issue link or scoped summary,
  2. A short, clear Claude Code prompt referencing that issue and `CLAUDE.md`, and
  3. A concise phone testing checklist.
- Note model selection when helpful (e.g., use **Sonnet** for routine CSS/UI tweaks and **Opus** for complex multi-file logic). Keep follow-up corrections in the existing feature issue/thread where appropriate.
