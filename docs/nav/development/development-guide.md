# Development Guide

## Getting Help

We use GitHub issues for tracking bugs and feature requests.

- 🐛 [Bug Report](https://github.com/linux-profile/email-profile/issues/new/choose)
- 📕 [Documentation](https://github.com/linux-profile/email-profile/issues/new/choose)
- 🚀 [Feature Request](https://github.com/linux-profile/email-profile/issues/new/choose)
- 💬 [General Question](https://github.com/linux-profile/email-profile/issues/new/choose)

## Development Setup

```bash
git clone https://github.com/linux-profile/email-profile.git
cd email-profile

poetry install --all-extras
poetry shell
```

## Git Workflow

This project follows a **Git Flow** branching model. All development happens on the `develop` branch.

```mermaid
---
config:
  gitGraph:
    mainBranchName: master
---
gitGraph
    commit id: "v0.5.0"
    branch develop
    checkout develop
    commit id: "start dev"
    branch feature/6
    checkout feature/6
    commit id: "feat: add sync"
    commit id: "fix: parse UID"
    checkout develop
    merge feature/6 id: "PR #7"
    branch docs/8
    checkout docs/8
    commit id: "docs: add guide"
    checkout develop
    merge docs/8 id: "PR develop"
    checkout master
    merge develop id: "Release v0.6.0" tag: "v0.6.0"
```

### Branch Naming

All branches must be created **from `develop`**:

| Type | Pattern | Example |
|------|---------|---------|
| Feature | `feature/<ISSUE-NUMBER>` | `feature/6` |
| Bug Fix | `bugfix/<ISSUE-NUMBER>` | `bugfix/12` |
| Documentation | `docs/<ISSUE-NUMBER>` | `docs/8` |

### Creating a Branch

```bash
git checkout develop
git pull origin develop
git checkout -b feature/123
```

## Commit Style

Commits follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). CI checks every pull request.

```
<type>(<scope>): <description> (#<ISSUE-NUMBER>)
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.

### Examples

```
feat(sync): add parallel fetch (#6)
fix(imap): parse the UID in fetch responses (#12)
docs(readme): list the supported providers (#8)
```

## Pull Requests

- Feature/bug/docs branches → open PR against **`develop`**
- Release branches → open PR against **`master`**

### Before Opening a PR

- [ ] Code follows the project style guidelines
- [ ] Tests added/updated and passing locally
- [ ] No new warnings introduced
- [ ] Documentation updated (if applicable)

## Releasing

1. Add the version section to `CHANGELOG.md` on a branch and merge it into `develop`.
2. Promote `develop` to `master` through a pull request.
3. Create the release `vX.Y.Z` from `master` on the Action Platform.
4. Deploy that release. The platform starts the publish workflow with `workflow_dispatch`, and the workflow uploads the package to PyPI.
5. Publish the documentation with `mkdocs gh-deploy`.

## Code Quality

### Linting & Formatting

```bash
ruff check .
ruff format .
```

### Tests

```bash
pytest
```

### Pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

## Project Structure

```
email_profile/
├── email.py                  # Main facade (Email class)
├── parser.py                 # RFC822 parser
├── providers.py              # Auto-discovery (DNS SRV, MX, known hosts)
├── retry.py                  # Exponential backoff
├── advanced.py               # Power-user re-exports
├── clients/
│   ├── imap/
│   │   ├── client.py         # IMAP session lifecycle
│   │   ├── mailbox.py        # Folder operations
│   │   ├── folders.py        # Folder mapping (EN/PT/ES)
│   │   ├── query.py          # Query builder (Q, Query)
│   │   ├── where.py          # Lazy search (Where)
│   │   ├── fetch.py          # Fetch spec builder (F, Fetch)
│   │   ├── parser.py         # IMAP response parsers
│   │   ├── sync.py           # Server → storage
│   │   └── restore.py        # Storage → server
│   └── smtp/
│       ├── client.py         # SMTP session
│       └── sender.py         # Send / reply / forward
├── core/
│   ├── abc.py                # Abstract base classes
│   ├── credentials.py        # Credential resolution
│   ├── errors.py             # Custom exceptions
│   ├── status.py             # IMAP status validation
│   └── types.py              # Type aliases
├── models/
│   └── raw.py                # SQLAlchemy ORM
├── serializers/
│   ├── email.py              # Message DTO
│   └── raw.py                # RawSerializer DTO
└── storage/
    ├── db.py                 # Session factory
    └── sqlite.py             # SQLite backend
```
