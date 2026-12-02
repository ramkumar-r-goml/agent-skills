# Control domains, evidence, and scoring

Each domain maps to the HIPAA Security Rule technical safeguards (45 CFR 164.312) or to a related requirement that code can show evidence for. Score only what the code, config, or a run shows.

## Scoring

Per domain, 0 to 4:

| Score | Meaning |
|---|---|
| 4 | Implemented, applied everywhere it should be, shown by code or config you read |
| 3 | Implemented with minor gaps |
| 2 | Implemented in some places, or only by a default you cannot confirm |
| 1 | Attempted but ineffective, or easy to bypass |
| 0 | Absent, or contradicted by the code |

Mark a domain `N/A` when the project has no such surface (no LLM, no UI). Mark a control `Not verifiable from code` when only a process, contract, or console setting can show it. Do not score it.

Overall score = sum of (score / 4 x weight) over applicable domains, divided by the sum of their weights, times 100.

| Band | Score |
|---|---|
| Strong | 85 to 100 |
| Adequate | 70 to 84 |
| Partial | 50 to 69 |
| Weak | under 50 |

Cap: one Critical finding limits the band to Partial, whatever the number.

Confidence per domain: High (read the code and saw it run or tested), Medium (read the code), Low (inferred from names or partial files). State it next to each score.

Severity of a finding: Critical (PHI reachable without authentication, PHI in public storage, plaintext PHI over the network or at rest, live secret in the repo), High (missing control the Security Rule expects), Medium (weak or inconsistent control), Low (hygiene).

## Domains

| # | Domain | Weight | 164.312 |
|---|---|---|---|
| 1 | Authentication and unique user identification | 12 | (a)(2)(i), (d) |
| 2 | Authorization and minimum necessary | 12 | (a)(1) |
| 3 | Session control and automatic logoff | 4 | (a)(2)(iii) |
| 4 | Audit controls | 14 | (b) |
| 5 | Transmission security | 10 | (e)(1) |
| 6 | Encryption at rest and key handling | 10 | (a)(2)(iv) |
| 7 | PHI exposure in logs, errors, URLs, analytics | 14 | (b), minimum necessary |
| 8 | Secrets and configuration | 5 | (a)(1) |
| 9 | Data integrity | 5 | (c)(1) |
| 10 | Retention, deletion, backups | 4 | related to 164.316(b)(2) |
| 11 | Dependencies and infrastructure config | 5 | related to 164.308(a)(1) |
| 12 | LLM and AI data flows (see `llm-and-aws.md`) | 5 | all of the above applied to model calls |

## What to check

**1 Authentication.** Every route or handler that returns or accepts PHI requires an identity. Look for auth dependencies, middleware, guards, API gateway authorizers. Identities are unique per person: no shared accounts, no static API key standing in for a user. Password rules and hashing use a slow hash (bcrypt, argon2, scrypt, PBKDF2). Admin and remote access paths use MFA, or a provider such as Cognito or an IdP that enforces it. The scanner's `route_files` list is a start: confirm auth by reading the router, middleware, and gateway config, not the file alone.

**2 Authorization.** Roles or scopes decide who sees which records. Object-level checks exist: a user cannot fetch another patient's record by changing an ID. Queries return only the fields the caller needs. Look for tenant or patient filters in queries and for role checks in handlers.

**3 Session control.** Token and session lifetimes are short and finite. Idle timeout exists for UI sessions. Refresh tokens can be revoked. Logout invalidates the session.

**4 Audit controls.** Reads, writes, exports, and deletes of PHI produce a record with who, what, when, and from where. The audit record holds identifiers and event types, not PHI values. It is append-only or sent to a store the app cannot edit. Failed logins and authorization failures are recorded. A record is written on the code path that touches PHI, not only in a wrapper nobody calls.

**5 Transmission security.** TLS on every external hop: client to API, service to service, service to database, service to third party. No plain `http://` outside localhost. No disabled certificate checks. Redirect from HTTP to HTTPS. Message queues and email do not carry PHI in plaintext. Database connections require TLS where the engine supports it.

**6 Encryption at rest.** Databases, object storage, volumes, backups, and queues are encrypted. Customer-managed keys (KMS) are preferred for PHI stores. Files written locally by the app (uploads, temp files, exports) are encrypted or removed. Field-level encryption for the most sensitive fields is a plus. No home-made crypto, no MD5 or SHA-1 for security use, no ECB mode, no hard-coded keys.

**7 PHI exposure.** PHI does not appear in application logs, exception messages, stack traces, URLs and query strings, analytics or APM events, error trackers, or client-side storage. Log statements that print whole request bodies, ORM objects, or LLM prompts count. Error responses do not echo PHI. Test data and fixtures use synthetic values. The scanner's `LOG-PHI`, `LOG-PAYLOAD`, and `PHI-IN-URL` signals start here.

**8 Secrets.** No credentials, keys, or tokens in source, config committed to git, Dockerfiles, notebooks, or CI files. Secrets come from a secret manager or environment. `.env` files are ignored by git. Treat any live-looking secret as Critical and tell the user to rotate it. Never print the value in the report.

**9 Integrity.** Inputs are validated. Queries are parameterized. Records that must not change silently use versioning, checksums, or signatures. File uploads are type and size checked. Deserialization of untrusted data is avoided.

**10 Retention and deletion.** The code has a way to delete or de-identify PHI when it is no longer needed, and backups and logs have a retention limit. Soft deletes that keep PHI forever are a gap unless justified. HIPAA requires documentation retention of 6 years, which is a policy item. Do not guess the client's retention period: record it as an open question.

**11 Dependencies and infrastructure.** Lockfiles exist. Known-vulnerable packages are checked (use the stack's audit command if present and the user agrees to run it). Infrastructure code has no public buckets, no `0.0.0.0/0` on database or admin ports, encryption flags on, logging on, and private networking for data stores. Containers do not run as root with the host mounted.

**12 LLM and AI.** See `llm-and-aws.md`.

## Proposed rule changes

In January 2025 HHS proposed a Security Rule update that would make encryption of ePHI at rest and in transit, MFA, and vulnerability scanning explicit requirements. Check its current status before relying on it. In the report, list these as `Proposed` in their own short table, never inside the score. A project that already meets them has lower future cost.

## Not verifiable from code

Always list these, and never score them: risk analysis, risk management plan, policies and procedures, workforce training and sanctions, Business Associate Agreements, contingency and disaster recovery plans, incident response procedures, physical safeguards, access review cadence, breach notification process, and console-only settings (for example an S3 bucket setting applied by hand). Say who must confirm each.
