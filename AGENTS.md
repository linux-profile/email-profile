# AGENTS.md

Rules an AI agent (or a new contributor) follows in this repo. Added by `action-platform install`; keep it current.

[Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/): `type(scope)!: description` — `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`. One commit per concern; stage files explicitly — never `git add .`. Enforced by git hooks (`action-platform install`) and CI.

Git-flow: work on `<kind>/<code>[-slug]` started with `action-platform branch <kind> <code>`. Kinds: `feature bugfix hotfix release support chore docs refactor test ci perf`. Never commit on `main`, `master` or `develop`; `feature`/`bugfix` merge into `develop`, `release`/`hotfix` into `main` and `develop`.

Never mention AI or AI tools in commit messages, pull request or issue text, code, comments, documentation, templates or skills: no Claude, Claude Code, Codex, Gemini, ChatGPT, Copilot, no `Co-Authored-By` trailer for an AI, no "Generated with", no "AI-assisted" badge. Enforced by git hooks and CI.

The platform keeps the project configuration; `action-platform release` cuts versions from `LAST_VERSION`; `action-platform gitflow audit` audits a branch before a pull request.

A deploy starts only when the platform dispatches the target's workflow with `workflow_dispatch` (inputs `version`, without the `v`, and `registry`) on an existing release tag. A workflow triggered by `release: published` or `push: tags` starts a deploy by creating a release, which breaks the rule: never write one.
