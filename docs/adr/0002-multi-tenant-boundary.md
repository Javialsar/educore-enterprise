# ADR-0002: Institution is the primary tenant boundary

- Status: Accepted
- Date: 2026-07-21

## Context

EduCore AI will serve multiple educational institutions. Curriculum, users, teachers, planning records, exports, and audit histories must not leak across institutions.

## Decision

Treat the institution identifier as a mandatory authorization boundary. Every tenant-owned query and command must derive its institution from the authenticated principal rather than trusting client-supplied tenant identifiers.

## Consequences

- Authorization tests are required for every tenant-owned capability.
- Cross-institution administration requires an explicitly separate platform role.
- Data exports and background jobs must retain tenant context.
