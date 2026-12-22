# ADR-0002 — Python Runtime Target

- **Status:** Accepted
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

Current runtime is Python 3.12.16 (Docker image `python:3.12-slim`, CI `setup-python 3.12`). Django 5.2.19 is installed; project is preparing Phase 4C modernization. The codebase includes compiled/native dependencies (psycopg2-binary, Pillow, numpy/pandas, lxml, cryptography, PyMuPDF, etc.) and an import-time spaCy model path (`en_core_web_sm==3.8.0`) used by recruitment features.

Official version verification (2026-12-22):
- Python 3.14.11 is the latest Python 3.14 maintenance release (released 2026-12-08, python.org release page / changelog / PSF blog).
- Python 3.15.3 is also stable (released 2026-12-08) but is newer/riskier for this stack.
- Django 6.1.4 supports Python 3.12, 3.13, 3.14, and 3.15 (as of Django 6.1.3 note in Django docs/FAQ; Django 6.1.4 release notes dated 2026-12-02).
- Django REST Framework official docs state support for Django 5.2/6.0/6.1 and Python 3.10-3.15; installed DRF 3.18.3 PyPI metadata includes Python 3.12-3.15 classifiers.

## Decision

1. Approve **Python 3.14.11** as the target runtime for Phase 4C (subject to Phase 4C.0/4C.1 compatibility validation and test gates).
2. Do **not** select Python 3.15.3 merely because it is newer during this phase.
3. Keep Python 3.12 as the rollback baseline until 3.14 validation passes (tests, startup, management commands, worker/scheduler, CI).
4. Upgrade runtime only in controlled commits (Docker/CI/runtime docs), after dependency compatibility assessment.

## Alternatives considered

- **Python 3.15.3 now**: rejected for Phase 4C initial target due higher ecosystem risk; may be revisited after 3.14 stabilization.
- **Stay on Python 3.12**: rejected as long-term modernization target, but remains baseline/rollback.
- **Python 3.13 first**: possible but unnecessary because 3.14 is stable and within Django/DRF support; 3.14 selected as approved target.

## Consequences

- Requires wheel/native-library verification for compiled deps and spaCy/model.
- Docker base images and CI must be updated consistently.
- May expose deprecation/runtime behavior differences; full regression suite required.

## Compatibility risks

- Compiled packages may lack cp314 wheels or require system libs/build toolchain changes.
- spaCy/model/runtime import path may fail on new interpreter.
- Third-party packages with undeclared support may break at runtime.
- CI/local/dev/prod Python drift if not updated together.

## Migration or rollback requirements

- Migration: assess compatibility (4C.0), then update Dockerfile/CI images to 3.14.11, rebuild, run checks/tests/smoke.
- Rollback: revert runtime-image/CI pins to Python 3.12.16; keep prior known-good image tag.

## Validation requirements

- `python --version` confirms 3.14.11 in target image/CI.
- `manage.py check`, `makemigrations --check --dry-run`, targeted tests, full backend suite pass.
- Scheduler/management commands/startup/gunicorn boot verified.
- spaCy import/model load path verified.
- No regression in existing API/mobile/browser flows covered by tests.

## Explicit approval evidence

User message (2026-12-22): explicit approval of ADR A-F; "ADR-0002: Python 3.14.11 is the approved target runtime."  
Constraint: do not bypass dependency compatibility or test gates.
