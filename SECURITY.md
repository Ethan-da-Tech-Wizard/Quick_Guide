# Security Policy

## Supported Versions

Security fixes are applied to the latest commit on the `main` branch.

| Version | Supported |
| ------- | --------- |
| `main`  | Yes       |

## Reporting a Vulnerability

Please report suspected security vulnerabilities privately using GitHub's **Report a vulnerability** feature under the repository's **Security** tab (GitHub Security Advisories).

When submitting a report, please include:

- A clear description of the vulnerability and its potential impact.
- Minimal steps to reproduce the issue.
- Affected file paths or endpoints.

Please do not disclose security vulnerabilities publicly in GitHub Issues or Pull Requests before a fix is available.

## Security Design Notes

- QuickGuide binds to `127.0.0.1:8080` by default for local-only use.
- Uploaded filenames are sanitized and confined to the configured `data/pdfs/` directory.
- API inputs (search queries, highlight colors, page numbers) are validated server-side with Pydantic and escaped client-side before DOM rendering.
