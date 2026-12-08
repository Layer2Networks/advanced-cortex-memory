# ACM v0.1 Threat Model (ACM-003)

Status: kept current with `master`; the independent security review is still pending (#13). It covers storage (`src/acm/storage.py`), redaction (`redaction.py`), the audit chain (`audit_chain.py`), export and briefing (`export.py`), the MCP stdio adapter (`server.py`) and the plugin packaging (`plugins/acm`).

## Deployment assumption for v0.1
A single OS user runs `acm-memory` as a local stdio subprocess of a trusted MCP client. There is no network listener. Remote or multi-user access is a v0.5 non-goal until authentication exists.

## Assets
Memory content and sources, project/user scope boundaries, the audit trail, the SQLite file and its `-wal`/`-shm` sidecars, migration backups (`*.bak-vN`), and user-confirmed policies.

## Trust boundaries
| # | Boundary | Untrusted side |
|---|---|---|
| B1 | MCP client → server tool arguments | the agent/LLM and any content it ingested |
| B2 | Stored memory → briefing/recall output → agent prompt | all memory text, including user-saved text |
| B3 | Process → filesystem | other local users, backup/sync tools |
| B4 | Schema migration | older or newer database files |

## Threats and controls
| Threat | Control | Test | Residual risk |
|---|---|---|---|
| Credential persisted, indexed or exported | `redact()` runs on content and source before INSERT, so before the FTS trigger fires and before any read/export | `test_redaction_positive`, `test_redaction_before_persistence_index_and_audit` | Pattern-based; novel formats and high-entropy strings with no key or prefix are missed |
| Secret echoed through audit/logs | Audit rows hold action, id and redaction count only, never content | `test_redaction_before_persistence_index_and_audit`, `test_delete_is_audited…` | none known |
| Junk or secret placed in metadata fields | `category` and `source_type` use allowlists; source length is capped and the field is redacted | `test_category_and_source_type_validation` | `observed_at` is free text (not yet validated) |
| Storage exhaustion / oversized prompt | 32,000-char content cap, 500-char source cap | `test_content_size_cap` | No per-project quota |
| Prompt injection via memory (B2) | Content stored verbatim as data; every read returns `trust` (`untrusted` unless user-confirmed); `policy` category requires `user_confirmed` and `source_type='user'`. Briefing entries, Markdown export headings and metadata are rendered on one line: any line break or control character becomes a visible marker, so stored text cannot forge a separate trusted-looking entry (#13 F1, applied on output so older rows are covered). `source` must be a single line on save | `test_untrusted_input_cannot_become_policy`, `tests/test_output_escaping.py` | The adapter must surface `trust` to the model; the agent can still choose to obey text |
| Silent overwrite of facts | `supersede()` creates a new version and marks the old one `superseded`; `history()` returns the chain | `test_supersede_preserves_history` | No conflict detection between independent memories |
| Cross-scope read/write/delete | Every query filters by `user_id` and `project_id`, including supersede, history and audit. The MCP adapter binds `user_id` from `ACM_USER_ID` (validated strictly, never rewritten) or the OS account. An account name that is not a valid ID is mapped to `sanitized-<sha256[:8]>`, so two different account names do not share a namespace by accident, and `Jane Doe` does not collide with an account named `Jane_Doe` (#20). Anyone can still set `ACM_USER_ID` to the mapped value; that is the existing configuration-not-authentication limit. No tool accepts `user_id` | `test_cross_scope_*`, `test_scope_and_restart`, `test_no_tool_accepts_user_identity`, `test_user_namespace_bound_by_server`, `test_os_account_normalisation_is_collision_free`, `test_normalised_os_account_is_isolated_from_literal_name`, `test_explicit_identity_is_never_normalised` | `ACM_USER_ID` is launch configuration, not authentication; `project_id` is still chosen per call within the bound user. The MCP adapter accepts only well-formed IDs: `project_id` must be the 24-hex value from `resolve_project`, `memory_id` a UUID, and the project key one line of at most 2048 characters. Malformed values are rejected before storage and are not audited (#13 F4, F8) |
| Audit log tampering | `audit_events` is hash-chained (schema v3): each row stores SHA-256 over the previous hash plus its own fields. `verify_audit_chain()` reports the first bad row; `audit_head()` returns the head and count to record outside the DB | `tests/test_audit_chain.py` (field edits, middle deletion, forged append, concurrent writers, v2→v3 backfill) | Anyone with file-write access can rebuild the whole chain, and deleting the newest rows leaves it internally valid. Both are detectable only against an externally recorded `audit_head()` |
| Deleted data recoverable from disk | `PRAGMA secure_delete=ON`; FTS5 `secure-delete` (SQLite ≥ 3.44) or `optimize` after each delete on older SQLite; v2 migration runs `optimize` to purge older residue | `test_deleted_content_not_recoverable_from_file` (both paths) | Superseded versions are retained by design; backups and OS/disk snapshots are outside ACM's control |
| Local disclosure of DB files (B3) | Parent dir 0700; db, `-wal`, `-shm` and backups chmod 0600 with umask 077 during open (POSIX) | `test_database_and_sidecars_private` (POSIX only) | No encryption at rest; Windows relies on profile ACLs |
| Symlink redirection of DB (B3) | Refuses symlinks, including dangling ones | `test_dangling_symlink_refused` | Parent-directory symlinks not checked |
| Plugin supply chain | The plugin launches `uvx --from git+https://github.com/Layer2Networks/advanced-cortex-memory.git@v0.1.0a2`, pinned to a release tag (#22); CI fails if a manifest tracks `@master` or drifts from the package version. The repository is public, so anyone can read the source that uv installs; the SessionStart hook only runs `git remote get-url` (read-only, with any `user:token@` part stripped from the output) and `echo`, and always exits 0 | `tests/test_plugin_manifests.py`, `scripts/plugin_smoke_test.py`, `claude plugin validate` | Git tags can be moved or re-pushed by anyone with push rights, and there is no signature check on what uv installs. Pinning a commit SHA, or tag protection rules, would close this. The marketplace itself is read from the default branch, so manifest changes still reach users when `master` changes |
| Unsafe migration (B4) | Each migration (v1→v2, v2→v3) is additive; a non-empty DB is backed up to `<db>.bak-v<N>` first; a newer schema is refused | `test_v1_database_migrates_with_backup`, `test_v2_database_migrates_and_backfills_chain`, `test_newer_schema_rejected` | Backups keep pre-migration residue; delete them after verifying the upgrade |

## Redaction design
- It is conservative and covers: key/value pairs (`password=`, JSON `"secret": "…"`, YAML `token:`), Bearer and `Authorization:` headers, URL userinfo passwords, PEM private keys (including unterminated ones), GitHub, AWS access key, Slack, Stripe-style, Google API, `sk-` style LLM keys, npm tokens and JWTs.
- **Known false positives:** prose like `secret: we chose X` loses its first word, because a key followed by `:` or `=` always redacts. A Bearer value must contain a digit, so "Bearer tokens are…" is kept.
- **Known false negatives:** bare high-entropy strings, AWS *secret* keys without a key name, custom token formats, and secrets split across fields or encoded (base64, URL encoding).
- Allowlist tests (`NEGATIVE`) pin behavior for common non-secret text: policies, token buckets, Git SHAs, UUIDs, plain URLs.
- Matched values are never logged or returned; only counts are kept.

## Open (tracked in #13)
Done since the first draft: identity binding (#11), provenance in briefings and the export tool (#12), the hash-chained audit log (#17), and the OS-account identity fallback (#20, fixed in #21).
1. Encryption at rest. The owner decision is OS full-disk encryption (BitLocker, FileVault, LUKS), documented as required for real data, plus a best-effort startup check.
2. Validating `observed_at` as ISO-8601 and adding per-project quotas.
3. An entropy-based secret detector, evaluated against a labelled corpus.
4. Parent-directory symlink checks for the DB path.
5. An independent security review and triage of its findings.
6. Protect release tags (tag rules), or pin the plugin to a commit SHA (see the plugin supply chain row; the tag pin is #22).

## Rollback
Schema changes are additive. To roll back: stop ACM, restore the matching `<db>.bak-v<N>` over `<db>` (remove the `-wal`/`-shm` sidecars), and check out the previous release. Data written after the upgrade is lost on rollback.
