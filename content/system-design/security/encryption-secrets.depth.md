## Decisions and trade-offs

- **Encryption at rest** by the platform protects lost disks, not a compromised application. Field-level encryption protects more and complicates search and keys.
- **Who holds the keys:** a managed key service is safer than keys beside the data.
- **End-to-end encryption** protects from the provider and removes server-side features.

## How it fails

Secrets committed to a repository, printed in logs or baked into images. A key that cannot be rotated because nobody knows what was encrypted with it. An expired certificate taking the service down. A lost key making data unrecoverable.

## In production

Keep secrets in a manager, give each service only its own, rotate them and scan repositories for leaks. Automate certificates and alert before expiry. Use envelope encryption so rotating a master key does not mean re-encrypting everything. Have a rehearsed procedure for a leaked credential: revoke, replace, check the logs for use.
