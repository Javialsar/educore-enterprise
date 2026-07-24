# Contributing to EduCore AI

## Branch model

- `main`: stable and releasable.
- `develop`: integration branch when the team grows.
- `feature/<issue>-<description>`: new capabilities.
- `fix/<issue>-<description>`: defect corrections.
- `docs/<description>`: documentation-only changes.

## Development workflow

1. Create or select an issue with acceptance criteria.
2. Create a focused branch.
3. Implement code, tests, and documentation together.
4. Run `make verify`.
5. Open a pull request using the repository template.
6. Require review before merging.

## Commit convention

Use Conventional Commits:

- `feat(planning): add institutional template versioning`
- `fix(auth): prevent cross-tenant access`
- `docs(architecture): record curriculum import decision`
- `test(workflow): cover publication permissions`

## Definition of Done

A change is complete only when:

- acceptance criteria are met;
- automated tests pass;
- security implications were reviewed;
- public contracts are documented;
- migrations and rollback instructions are included when applicable;
- no secrets or personal data are committed.
