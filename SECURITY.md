# Security Policy

## Supported versions

Security fixes go into the latest release. Please upgrade before reporting:

```bash
uv tool upgrade vectile
```

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Report privately through
[GitHub Security Advisories](https://github.com/whyzgeek/VecTile/security/advisories/new).
Include what you found, how to reproduce it, and the impact you expect. You
should get a reply within a week.

## Threat model

Vectile is a local application: the server listens on `127.0.0.1` only and
processes files the user chooses to open. Issues we especially want to hear
about:

- A crafted image, PDF or SVG that runs code, reads files, or makes network
  requests (for example through SVG external references)
- A way for a web page in another tab to reach the local Vectile server and
  read or change a user's session
- A file that crashes or hangs the server despite the trace time and memory
  limits
