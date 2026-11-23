# ACM v0.1 Threat Model (ACM-003)

Status: draft for owner and security review. It covers the local storage layer (`src/acm/storage.py`, `src/acm/redaction.py`) and the MCP stdio adapter (PR #7).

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
| Threat | Control in this branch | Test | Residual risk |
|---|---|---|---|
| Credential persisted, indexed or exported | `redact()` runs on content and source before INSERT, so before the FTS trigger fires and before any read/export | `test_redaction_positive`, `test_redaction_before_persistence_index_and_audit` | Pattern-based; novel formats and high-entropy strings with no key or prefix are missed |
| Secret echoed through audit/logs | Audit rows hold action, id and redaction count only, never content | `test_redaction_before_persistence_index_and_audit`, `test_delete_is_audited…` | none known |
| Junk or secret placed in metadata fields | `category` and `source_type` use allowlists; source length is capped and the field is redacted | `test_category_and_source_type_validation` | `observed_at` is free text (not yet validated) |
| Storage exhaustion / oversized prompt | 32,000-char content cap, 500-char source cap | `test_content_size_cap` | No per-project quota |
| Prompt injection via memory (B2) | Content stored verbatim as data; every read returns `trust` (`untrusted` unless user-confirmed); `policy` category requires `user_confirmed` and `source_type='user'` | `test_untrusted_input_cannot_become_policy` | The adapter must surface `trust` to the model; the agent can still choose to obey text |
| Silent overwrite of facts | `supersede()` creates a new version and marks the old one `superseded`; `history()` returns the chain | `test_supersede_preserves_history` | No conflict detection between independent memories |
| Cross-scope read/write/delete | Every query filters by `user_id` and `project_id`, including supersede, history and audit | `test_cross_scope_*`, `test_scope_and_restart` | **Scope IDs are caller-supplied (B1).** See "Open" |
| Deleted data recoverable from disk | `PRAGMA secure_delete=ON`; FTS5 `secure-delete` (SQLite ≥ 3.44) or `optimize` after each delete on older SQLite; v2 migration runs `optimize` to purge older residue | `test_deleted_content_not_recoverable_from_file` (both paths) | Superseded versions are retained by design; backups and OS/disk snapshots are outside ACM's control |
| Local disclosure of DB files (B3) | Parent dir 0700; db, `-wal`, `-shm` and backups chmod 0600 with umask 077 during open (POSIX) | `test_database_and_sidecars_private` (POSIX only) | No encryption at rest; Windows relies on profile ACLs |
| Symlink redirection of DB (B3) | Refuses symlinks, including dangling ones | `test_dangling_symlink_refused` | Parent-directory symlinks not checked |
| Unsafe migration (B4) | v1→v2 is additive; a non-empty DB is backed up to `<db>.bak-v1` first; a newer schema is refused | `test_v1_database_migrates_with_backup`, `test_newer_schema_rejected` | The backup keeps pre-migration residue; delete it after verifying the upgrade |

## Redaction design
- It is conservative and covers: key/value pairs (`password=`, JSON `"secret": "…"`, YAML `token:`), Bearer and `Authorization:` headers, URL userinfo passwords, PEM private keys (including unterminated ones), GitHub, AWS access key, Slack, Stripe-style, Google API, `sk-` style LLM keys, npm tokens and JWTs.
- **Known false positives:** prose like `secret: we chose X` loses its first word, because a key followed by `:` or `=` always redacts. A Bearer value must contain a digit, so "Bearer tokens are…" is kept.
- **Known false negatives:** bare high-entropy strings, AWS *secret* keys without a key name, custom token formats, and secrets split across fields or encoded (base64, URL encoding).
- Allowlist tests (`NEGATIVE`) pin behavior for common non-secret text: policies, token buckets, Git SHAs, UUIDs, plain URLs.
- Matched values are never logged or returned; only counts are kept.

## Open (not in this branch)
1. **Identity binding (P0, PR #7 follow-up):** the MCP adapter must take `user_id` from server-side configuration (`ACM_USER_ID` env or the OS account), not from tool arguments. Until then, any MCP caller can name any namespace.
2. The adapter should expose `trust`, `source_type` and provenance in briefings and return the export tool (#2).
3. Encryption at rest, a key rotation policy, and a tamper-evident (hash-chained) audit log.
4. Validating `observed_at` as ISO-8601 and adding per-project quotas.
5. An entropy-based secret detector, evaluated against a labelled corpus.

## Rollback
The schema change is additive. To roll back: stop ACM, restore `<db>.bak-v1` over `<db>`, and check out the previous release. Data written after the upgrade is lost on rollback.
