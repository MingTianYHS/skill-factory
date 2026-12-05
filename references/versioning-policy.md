# Versioning policy

- Baselines are immutable snapshots.
- Candidates are isolated copies based on an exact version.
- Content hashes identify bytes; IDs identify logical objects.
- Never overwrite an existing baseline or candidate.
- External source changes invalidate stale candidate assumptions and require reconciliation.
- Git history is not an approval record and a commit is not a release.
