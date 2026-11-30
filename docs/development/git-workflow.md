# Git Workflow — HRIS Management

Permanent development rule, established 2026-11-30 before Phase 3 implementation. Git is the engineering audit trail for this project, not merely a backup mechanism.

## 1. Repository identity and verified synchronization

| Item | Value |
|---|---|
| Local repository root | HRIS Management monorepo (`backend/`, `mobile/`, `infrastructure/`, `docs/`, `scripts/`) |
| Remote name | `origin` |
| Remote URL | `https://github.com/galihagussaputra/hris-management.git` |
| Primary branch | `main` (renamed from local `master` with history preserved) |
| Visibility | Public (inherited from the remote; do not change without explicit instruction) |
| Authentication | GitHub CLI (`gh auth setup-git`) credential helper over HTTPS; tokens are never stored in Git config or the remote URL |
| Active account | `galihagussaputra` (GitHub id `48227566`) |

Synchronization evidence (2026-11-30):

- Remote was empty before the first push: `git ls-remote origin` returned no refs; GitHub API reported `size: 0`, `default_branch: main`.
- Active GitHub account verified: `galihagussaputra` (API id `48227566`), `Git operations protocol: https`, token scopes include `repo`.
- `git push -u origin main` → `* [new branch] main -> main`, `branch 'main' set up to track 'origin/main'`.
- `git rev-parse main origin/main` returned the same commit `bf416ffb42ca4047d68ff675007bf9e675ba85b1`.
- GitHub API commits for `main` returned exactly two commits, in order: `f4662d10` (Phase 0–2 foundation) then `bf416ffb` (verification fixes). No force push, reset or history rewrite was used.

> Evidence note: the active account was `galihagussaputra` with API id `48227566`; token values were masked and are not recorded.

## 2. Commit granularity

Starting with Phase 3, every independently meaningful feature or logical change gets its own commit. Do not accumulate an entire phase into one large commit, and do not commit trivial line edits individually.

A commit may bundle multiple related edits only when they form one coherent feature (for example: a model + its migration + its focused tests + its documentation).

Examples of valid logical commits:

- `feat: add section organizational model`
- `feat: add group organizational model`
- `feat: implement organization hierarchy validation`
- `feat: add employee immutable identifier`
- `feat: implement employee lifecycle`
- `feat: add employee movement workflow`
- `fix: enforce employee organization scope`
- `test: add organization hierarchy regression tests`
- `docs: document organization structure`

## 3. Commit process (mandatory cycle)

For each feature or logical change:

1. **Discovery** — inspect upstream and first-party code; record the gap and scope.
2. **Design** — write the target model/API/permission design and migration strategy before coding.
3. **Implementation** — keep upstream app boundaries intact; first-party code lives in `backend/hris_*`.
4. **Migration** — add a migration for every schema change; never edit upstream migrations.
5. **Targeted tests** — run the narrowest relevant suite first.
6. **Regression tests** — run the relevant broader suites (including prior phase gates when affected).
7. **Static checks** — `manage.py check`, `makemigrations --check --dry-run`, formatter/analyzer where available.
8. **Diff review** — inspect `git diff` and stage only files belonging to this feature.
9. **Documentation and evidence** — record commands, outputs and verdicts in `docs/testing/test-results.md` and the relevant design/audit document. Never report CONDITIONAL PASS as PASS.
10. **Commit** — conventional message, then verify the working tree before starting the next feature.

## 4. Verification checkpoint before each commit

Do not proceed to the next feature while the current one has:

- unresolved critical defects;
- failed required tests;
- unreviewed migrations;
- undocumented major changes;
- uncommitted unrelated modifications.

If a feature cannot pass its required checks: do not claim PASS; document the issue; keep the changes isolated; report explicitly whether the changes were committed or remain uncommitted; do not start dependent features until the blocker is assessed.

## 5. Commit safety (prohibited)

- Amending, squashing or rewriting existing foundation commits (`f4662d10`, `bf416ffb`) or any published commit.
- Force push, `push --force-with-lease`, `reset --hard`, or destructive history rewriting.
- Committing secrets, `.env`, credentials, database dumps, generated tokens or sensitive employee data.
- Automatically including unrelated changes with `git add -A` without reviewing the staged diff.
- Removing or altering upstream licence files, notices, provenance or `UPSTREAM.md` entries.

## 6. Feature commit evidence format

For every feature commit, report:

- feature name;
- commit hash and message;
- files changed;
- migration details;
- tests executed and exact results;
- remaining issues;
- git working tree status.

Records belong in `docs/testing/test-results.md` (evidence) and the relevant design/audit doc (intent and decisions). Phase 2 runtime evidence already recorded there remains valid and is not repeated unless a regression requires it.

## 7. Phase 3 subphase commit plan

Each subphase is executed independently: Discovery → Design → Implementation → Migration → Testing → Review → Documentation → Git Commit → Verification. Do not automatically advance through subphases without reviewing quality gates.

| Subphase | Planned logical commits (one per item, adjusted after design review) |
|---|---|
| 3A Organization Structure | organization design doc; Company/Department mapping fixes if any; Section model; Group model; Job Title model; Job Level model; Grade model; Position model; hierarchy validation; effective dating/history; API serializers; permission policy; regression tests |
| 3B Employee Management | immutable identifier; identity service/backfill; organizational assignment; job architecture assignment; reporting relationships; lifecycle state machine; history aggregation; sensitive-field policy |
| 3C Employee Movement | movement model and state machine; promotion/demotion; transfers (department/section/group); job title/position/grade/level changes; manager and employment-type changes; approval workflow; effective-date processor; history preservation |
| 3D Consolidated Validation | migration safety review; API compatibility tests; permission enforcement tests; data-integrity tests; workflow regression suite; final evidence report |

Phase 3A begins with discovery and design only. Models and migrations require a separate, explicit go-ahead after the design review.
