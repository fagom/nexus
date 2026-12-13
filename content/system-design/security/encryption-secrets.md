## What encryption protects, and what it doesn't

Encryption makes data unreadable without the key. It protects against specific threats: someone sniffing network traffic, a stolen disk or backup, a cloud operator browsing raw storage, a misconfigured bucket. It does **not** protect against an attacker who controls your running application, which holds the keys and decrypts data to do its job, nor against a legitimate user who is authorised to read it. Be precise in designs about **which threat** each layer addresses.

## In transit: TLS

**TLS** (HTTPS) encrypts and authenticates connections. In the handshake, the client and server agree on fresh session keys using ephemeral Diffie–Hellman (which gives **forward secrecy**: stealing the server's long-term key later doesn't decrypt recorded traffic), and the server proves its identity with a certificate chained to a trusted authority. TLS 1.3 needs one round trip (zero on resumption).

In system design:

- TLS everywhere on the public edge, with automated certificates (ACME / Let's Encrypt, cloud certificate managers) and HSTS.
- **Inside** the network too. "Internal" networks get breached; service meshes make **mTLS** between services routine, and the client certificate doubles as the service's identity.
- Terminating TLS at a load balancer is fine if the hop behind it is also encrypted or fully trusted.

## At rest: disks, databases and envelope encryption

Cloud storage and managed databases encrypt at rest by default with provider-managed keys, which covers stolen disks and decommissioned hardware. For stronger control, use **customer-managed keys** in a **KMS** (AWS KMS, Google Cloud KMS, Azure Key Vault) or an HSM.

You don't encrypt terabytes directly with a KMS key; KMS calls are slow and rate-limited. Instead use **envelope encryption**:

1. Generate a random **data encryption key (DEK)** locally, and encrypt the data with it (AES-256-GCM).
2. Ask KMS to encrypt the DEK with a **key encryption key (KEK)** that never leaves KMS.
3. Store the **encrypted DEK alongside the data**, and throw away the plaintext DEK.
4. To read: send the encrypted DEK to KMS, which checks IAM permissions, logs the access, and returns the plaintext DEK. Decrypt locally (and cache the DEK briefly).

The benefits: fast bulk encryption, a central audited policy on who can decrypt, and cheap **rotation**, because rotating the KEK only re-encrypts small DEKs, not all the data.

**Field-level encryption** adds protection for especially sensitive columns (national ids, card data, health data), so a database dump or an analyst with SQL access sees ciphertext. If you need lookups on an encrypted field, store a keyed hash (HMAC) of it as a separate column to match on.

**Crypto-shredding**: encrypt each user's data with their own key; deleting the key makes every copy, including backups, unreadable. That's a practical way to honour deletion requests in immutable logs.

## Secrets management

Secrets are the credentials systems use: database passwords, API keys, signing keys, OAuth client secrets.

- **Never in source code or images.** Leaked repositories are scanned by attackers within minutes. Use secret scanning in CI and pre-commit hooks.
- Store them in a **secrets manager** (HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager), fetched at runtime with the workload's identity, and audit every access.
- Prefer **dynamic, short-lived credentials**: Vault can mint a database user valid for 1 hour; cloud workloads get temporary credentials from their role. A leaked credential then expires on its own.
- **Rotate** regularly and automatically, and design applications to pick up new secrets without a restart, and to accept two valid secrets during the rotation window.
- Keep secrets out of logs, error messages, URLs and crash dumps.

## Worked example: a payments platform

- Edge: TLS 1.3, HSTS; inside: mesh mTLS with 24-hour workload certificates.
- Card numbers are never stored by the platform. A PCI-scoped **tokenisation** service stores them encrypted under an HSM-backed key and returns a token used everywhere else.
- Customer PII columns use field-level envelope encryption with per-tenant KEKs in KMS. Decrypt permission is granted only to the two services that need it, and every KMS decrypt is logged and alerted on anomalies.
- Database credentials are dynamic (Vault, 1-hour TTL); third-party API keys live in the secrets manager with 90-day rotation; secret scanning blocks commits that contain key patterns.

## What interviewers probe

- **Mid level:** TLS for transit, encryption at rest, and never committing secrets.
- **Senior:** envelope encryption with a KMS, key rotation, field-level encryption for sensitive data, mTLS internally, and short-lived credentials.
- **Staff:** threat modelling (which layer stops which attacker), key hierarchy and blast radius, compliance scope reduction (tokenisation), incident response for leaked keys, and crypto agility for future algorithm changes.
