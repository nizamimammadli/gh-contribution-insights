# Contributing

Thanks for helping improve `gh-contribution-insights`.

## Workflow

1. Open an issue describing the user need or defect.
2. Create a focused branch from `main`.
3. Add or update tests with the implementation.
4. Run `python -m unittest discover -s tests -v` on Python 3.10 or newer.
5. Open a pull request that explains the behavior and links the issue.

Keep the runtime dependency-free unless a proposal demonstrates a clear benefit
that cannot reasonably be achieved with the Python standard library.

## Data and security

- Never add tokens, copied private data, or API responses containing personal data.
- Keep API operations read-only.
- Treat logins, repository names, and profile text as untrusted input.
- Document any new API permissions before adding a feature that needs them.

Bug reports should include the command, Python version, expected result, and a
minimal sanitized error. Do not paste authentication headers or tokens.
