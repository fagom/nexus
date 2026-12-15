## 1
Traffic inside a data centre can be observed by a compromised host or a misconfiguration. Mutual TLS also proves which service is calling. A common gap is TLS ending at the load balancer, with passwords then crossing the internal network in plain text.

## 2
Disk encryption is transparent to anyone who can query. Encrypting a national ID in the application means a database dump shows only ciphertext.

## 3
This is envelope encryption. Rotating the master key re-wraps small data keys, and the KMS logs every use, which shows who decrypted what.

## 4
A key committed to a repository stays in its history for ever. Workload identity and short lifetimes limit what a leak is worth. For example, a database login issued for one hour is useless to someone who finds it in last month's logs.

## 5
Erasing one user from years of backups is impractical; destroying their key is not. Losing a key by accident destroys data just as surely. Deletion then takes one operation, and you can show an auditor exactly when it happened.
