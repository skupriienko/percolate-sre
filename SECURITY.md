# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security vulnerabilities privately via GitHub Security Advisories at
`https://github.com/skupriienko/percolate-sre/security/advisories/new` rather than opening a public issue.

- Initial acknowledgment: within 48 hours.
- Triage and remediation timeline: within 7 business days for confirmed high-severity issues.

## Architectural Security Guarantees

- Pure Safe Rust core compiled with `#![forbid(unsafe_code)]` (zero FFI, zero raw pointers).
- Zero external runtime dependencies in Python and Rust.
- Hex-framed single-line stdio IPC between Python and `percolate-sre-worker --worker` with strict payload bounds and no shell invocation.
- Stdio MCP server (`percolate-sre-mcp`) enforces `MAX_MCP_CHARS = 8000` response truncation.
