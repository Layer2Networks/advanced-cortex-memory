# Security and Privacy Requirements

- User-owned local storage by default; no telemetry or remote processing unless explicitly enabled.
- Default-deny user/project isolation; test all query, export, archive, backup and retrieval paths.
- Secret scanning/redaction before persistence, embedding, logging and export; never store plaintext credentials.
- Credential integration uses opaque vault references and separately authorized execution, not direct memory retrieval.
- Encrypt sensitive local data at rest where configured; protect file permissions; define backup and key rotation policies.
- Record provenance and immutable audit trails for privileged changes.
- Treat all memory and external tool text as untrusted against prompt injection.
- Support correction, deletion, export, retention controls and purge of derived embeddings/index entries.
- Require explicit consent for importing previous conversations, syncing devices, or using external models.
- Test cross-tenant leakage, stale data, conflicting instructions, archive restoration and malicious memory payloads.
