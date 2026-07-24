# Security Policy

EduCore AI processes educational and potentially personal information. Security and privacy are release criteria, not optional enhancements.

## Reporting a vulnerability

Do not publish sensitive vulnerability details in a public issue. Report the vulnerability privately to the repository owner with:

- affected component and version;
- reproduction steps;
- potential impact;
- suggested mitigation, when available.

## Baseline controls

- Never commit production credentials or personal data.
- Use a strong unique `SECRET_KEY` outside source control.
- Apply least privilege and tenant isolation.
- Review authorization on every write and export operation.
- Keep dependencies updated and review automated security findings.
- Log security-relevant actions without exposing passwords, tokens, or sensitive student data.
