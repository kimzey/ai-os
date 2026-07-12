---
description: Scaffold a new code project with your defaults (Go Clean Arch or SvelteKit)
argument-hint: <kind: go|sveltekit|next> <name>
---

Scaffold a new project. Args: **$ARGUMENTS**.

Parse `<kind> <name>` from arguments. If kind not given, ask which: `go` (Go Clean Arch service), `sveltekit` (SvelteKit + shadcn-svelte), or `next` (Next.js App Router + shadcn).

Use the corresponding recipe in `$KB_ROOT/kb/recipes/`:
- `go-clean-service.md` → for `kind=go`
- `sveltekit-shadcn-app.md` → for `kind=sveltekit`
- `nextjs-app-router.md` → for `kind=next`

Steps:
1. Confirm target directory with the user (default `~/code/<name>/`).
2. Read the recipe's file tree + content.
3. Create files in target dir.
4. Run init commands listed in the recipe (`go mod init`, `pnpm install`, etc.) using Bash.
5. After scaffolding, write `$KB_ROOT/kb/decisions/$(date +%Y-%m-%d)-new-project-<name>.md` capturing the stack choice.
6. Return: project path + next 3 commands to run.

If the recipe doesn't exist, refuse and tell the user: "Recipe missing — write `$KB_ROOT/kb/recipes/<file>.md` first or pick another kind."
