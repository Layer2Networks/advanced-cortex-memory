# Public release readiness

## Recommendation

Start with invited testers using disposable data. After licensing, distribution and security gates close, publish a single-user local alpha and invite issues and fork-based pull requests. Keep the official Layer2Networks repository, release signing and website under maintainer control. A public download for a local MCP server is the proposed first release. A hosted or multi-user service is a separate project.

## Copyright and commercial licensing

Retain Layer2Networks, LLC copyright notices for its original work. Check existing contributions and third-party components for distribution rights. Keep a release copyright and notices file and record the rights and license associated with each dependency and contributed change.

The proposed model permits source inspection and community contributions under approved source-available terms and requires a separate paid agreement for commercial use. Define covered uses explicitly, including internal business use if intended, managed hosting, embedding, commercial distribution and paid forks. Agree on the royalty basis, metering, payment terms and exceptions before making offers. Commercial restrictions are incompatible with the Open Source Definition. Use “source-available” in future copy if this model is adopted. This document grants no license. [Open Source Definition](https://opensource.org/osd)

GitHub forks help contributors work independently. Allow development forks only within approved terms, require notices to be retained, and distinguish official upstream releases and branding. Review GitHub's public repository permissions against the intended terms. A contributor agreement should document the rights Layer2Networks needs to ship community changes under both sets of terms. A contribution attestation alone does not assign copyright. Settle the contribution agreement, attribution and whether any assignment is needed before accepting external code.

## Review evidence and publication gates

| Area | Evidence | Gate |
|---|---|---|
| Version | Website lists 0.1.0a2 as private alpha. Git tag v0.1.0a2 points to da4db86. GitHub has a prerelease entry for a1 only. | Prepare the first public version from an approved commit. If launch code, install manifests or behavior change, cut a new version. Preserve existing tag history. |
| Tests | 100 tests passed on master at 9638efc on macOS with Python 3.14.6. The #31 branch passed 182 tests on the same platform. There are successful master CI runs for the current commit. | Review and merge relevant fixes, rerun CI on release commit, and complete clean-device installs for each advertised host client. |
| Output handling | PR #31 has unmerged output escaping and MCP ID validation changes. PR #29 proposes a consistent project key at session start. | Review the changes and rerun the plugin smoke test and cross-session recall with synthetic data. |
| Local data safeguards | Scope checks, POSIX file permissions and redaction tests exist. The threat model tracks redaction limits, parent-directory handling, backup retention and local identity assumptions. | Review tracked risks in #13 and decide which to fix for public alpha. Document accepted residual limits and verify the chosen storage and backup guidance. |
| History and rights | Gitleaks scanned reachable local history and reported one synthetic private-key fixture in the historical test file. This review found no confirmed credential in that scan. | Rerun before release. Separately inspect GitHub issues, PRs, attachments, Actions artifacts, release assets and all branches proposed for public exposure. Verify notices and contribution rights. |
| Installer provenance | Plugin currently launches from a Git tag. No repository rulesets were reported by the GitHub API in this review. | Verify existing controls and adopt immutable release references or enforced tag protection with a documented verification path. |
| Legal and collaboration | No final public license or commercial agreement is in place. | Approve terms and contributor workflow. Configure branch review, issue/PR templates, private vulnerability reporting and maintainer permissions. |
| Website | Product page is live and labels the build private alpha. | When publishing, verify the public GitHub link, exact version, install guide, licensing summary, commercial inquiry route and release downloads from a signed-out browser. |

## Proposed website copy after approval

Advanced Cortex Memory lets Claude Code and Codex CLI restore project context using a memory database on your computer. The public alpha is designed for a single trusted user. Read the installation guide, review the source, or help by reporting an issue or proposing a patch. For business or commercial use, contact Layer2Networks about licensing.

Use only the clients and operating systems verified for the release. Link to the exact tagged release, the version-matched installation guide, the contribution guide and the approved license.

## Claude Code verification on macOS

Claude Code 2.1.212 validated the marketplace and plugin manifests. Installation succeeded in an isolated configuration, and `claude mcp list` reported the plugin connected to the tagged v0.1.0a2 server. Both plugin manifests passed the tagged-release MCP smoke test, including saving a synthetic note, recovering it after restart, and checking user-scope isolation. The isolated Claude profile had no account login, so an in-client model-driven save and recall was not completed in this run.
