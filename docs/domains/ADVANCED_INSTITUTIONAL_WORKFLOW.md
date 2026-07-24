# Advanced Institutional Workflow Domain

Version 1.7 formalizes review rounds, assigned reviewers, categorized observations, SLA deadlines and sequential approval stages. Publication is blocked while open observations or incomplete approvals exist.

## Main invariants
- A review round belongs to one planning and one reviewer.
- A round cannot complete while observations remain open.
- Approval stages execute in ascending order.
- Publication requires zero open observations and all configured stages approved.
- Tenant isolation is enforced through the planning teacher institution.
