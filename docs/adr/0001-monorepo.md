# ADR-0001: Adopt a modular monorepository

- Status: Accepted
- Date: 2026-07-21

## Context

EduCore AI requires coordinated evolution of a web client, API, data model, infrastructure, documentation, examples, and future shared packages. The initial team is small and must preserve end-to-end traceability.

## Decision

Use a modular monorepository with top-level boundaries for `backend`, `frontend`, `docs`, `examples`, infrastructure, and future reusable packages.

## Consequences

- One pull request can contain a complete vertical capability.
- CI validates contracts across layers.
- Repository governance remains centralized.
- Domain boundaries must still be enforced in code to avoid a monolith without structure.
