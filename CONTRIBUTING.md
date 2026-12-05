# Contributing to ACM — Advanced Cortex Memory

Thank you for your interest in improving ACM. We want this project to become a welcoming, security-conscious open-source community for local-first AI memory.

**Current status:** the repository is private and open-source licensing is still under corporate review. This file establishes the intended contribution workflow; it does **not** grant rights to copy, fork, distribute or reuse the code. Public contributions begin after the security/history review, approved LICENSE, and visibility change described in [docs/OPEN_SOURCE_RELEASE.md](docs/OPEN_SOURCE_RELEASE.md).

## Ways to help after public launch

- Test clean installations on Windows, macOS and Linux, and report actual client versions.
- Improve documentation, onboarding, examples, packaging and accessible UI/branding.
- Improve memory retrieval, project isolation, SQLite maintenance, performance and export.
- Add automated tests and reproducible compatibility reports for MCP clients.
- Review security assumptions and propose safer defaults.

## Proposed pull request workflow

1. Check the issue tracker to avoid duplicate work; for larger changes, open an issue first.
2. Fork the **public, licensed** repository, create a topic branch and keep the PR focused.
3. Run the development checks:
   ```bash
   python -m pip install -e ".[dev]"
   python -m ruff check src tests scripts
   python -m mypy
   python -m pytest -q
   ```
4. Add or update tests and user-facing docs for every behavior change.
5. Open a pull request describing the problem, solution, OS, relevant client versions, tests, security/privacy impact, and rollback approach.
6. Address automated checks and maintainer review. Do not assume PR submission means acceptance.

## Security and privacy

**Never include real memory databases, credentials, access tokens, host inventories, customer data, or real user conversations in issues or pull requests.** Replace examples with synthetic test data and sanitize logs.

Please do not post exploitable security vulnerabilities as public issues. Until a formal coordinated-disclosure channel is established, use the corporate [contact form](https://www.layer2networks.com/contact-us/) and request a private security contact. See [docs/SECURITY.md](docs/SECURITY.md) and [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Expectations

ACM is currently a local single-user alpha. It does not encrypt its own storage, automatic capture is incomplete, and remote/untrusted multi-user deployment is unsupported. Contributions must not promise protections or features that are not implemented and tested. Respect the approved ACM product icon and the Layer2Networks corporate identity; do not redraw or modify the corporate logo.

**Your memory. Your infrastructure. Your control.**  
ACM is developed by Layer2Networks, LLC.
