## 1
### Start with what encryption is

You have a message and a secret number called a **key.** Encryption is a function that scrambles the message using the key, so that only someone with the right key can unscramble it.

```
"salary: 1,85,000"  ──encrypt with key──▶  "9fA2x1Qp7..."
"9fA2x1Qp7..."      ──decrypt with key──▶  "salary: 1,85,000"
```

The scrambled form is called **ciphertext.** With modern algorithms such as AES, someone who has the ciphertext and not the key has, for all practical purposes, nothing. That is the whole capability. **Everything else in this lesson is about where the key is and who can use it.**

### Where is the data exposed?

A useful way to organise the subject. A customer's data exists in three situations:

- **In transit**: moving over a network
- **At rest**: sitting on a disk, in a database, in a backup
- **In use**: in the memory of a program working on it

Each has different attackers and different defences. This step is the first one.

### In transit

A customer of a lending app, in a café, submits their income and PAN number. Those bytes pass through the café's router, their ISP, several networks in between and into your data centre. **Without encryption, each of those hops can read them and change them.**

**TLS**, the S in HTTPS, fixes this, and it provides three separate things:

| Property | Meaning | Without it |
|---|---|---|
| **Confidentiality** | Nobody in between can read it | The café owner reads the PAN number |
| **Integrity** | Nobody in between can alter it unnoticed | A router changes the bank account in the form |
| **Authentication of the server** | You are talking to who you think | A lookalike server collects the form |

The third comes from the server's **certificate**: a document, signed by an authority the browser trusts, saying that this public key belongs to `lending.example`. An impostor cannot present a valid one.

### The mistake: stopping at the front door

Many systems do this:

```
phone ══TLS══▶ load balancer ───plain HTTP───▶ service ───plain───▶ database
```

Encrypted from the phone to the load balancer and **in clear text from there on.** The reasoning is "that part is our private network".

Consider who can read that traffic: anyone who compromises **one** container in the network, a misconfigured debugging tool capturing packets, a logging proxy someone added. Attackers who get a small foothold inside a network and then listen are a standard story in breach reports. **"Internal" is not the same as "trusted".**

So encrypt the inside too:

```
phone ══TLS══▶ LB ══TLS══▶ service ══TLS══▶ database
```

Between services, use **mutual TLS**, where both sides present certificates, so the database connection is private *and* the database knows which service is connecting. To the database, it is usually a connection setting:

```
postgres://app@db:5432/loans?sslmode=verify-full
```

`verify-full` matters. Weaker modes encrypt without checking who is on the other end, which leaves you open to an impostor.

### What TLS does not do

Be precise about its limits, because this is where the rest of the lesson comes from. TLS protects data **while it is moving.** The moment it arrives:

- the service has it **in plain text**, in memory
- the service may write it to a **log**
- the database stores it **on disk as it is**
- the nightly **backup** contains it

A connection can be perfectly encrypted and deliver a PAN number into a table that any analyst can `SELECT`.

### Reading the diagram

A client with TLS 1.3 to a customer service labelled with an mTLS identity, and the service connected to a database whose label already hints at where we are going: "ciphertext + encrypted DEK". This step is only the arrows. The next is the box on the right.

### What an interviewer will push on

*"We terminate TLS at the load balancer. Is that enough?"* It protects the public hop only. I would re-encrypt from the balancer to services and from services to data stores, with certificate verification, since a compromised host inside the network could otherwise read or alter traffic.

> **New words**
> - **Ciphertext / plaintext:** data after encryption / data before encryption.
> - **Key:** the secret value used to encrypt and decrypt.
> - **TLS:** Transport Layer Security. The protocol that encrypts and authenticates network connections.
> - **Certificate:** a signed document binding a public key to an identity, such as a domain name.

### Check yourself

**1. Name the three properties TLS gives a connection.**
Confidentiality, integrity and authentication of the server.

**2. All traffic to your database is over TLS. Is the data in the database encrypted?**
Not by that. TLS protects it in transit. What is stored is a separate matter.

## 2
### "Our database is encrypted"

Someone asks whether customer data is safe, and the answer comes back: yes, we have encryption at rest, it's a checkbox in the cloud console and it is ticked.

Test that claim against three incidents. It is one of the most useful exercises in the subject.

### Incident 1: a disk is stolen

A technician walks out of a data centre with a hard drive from your database server. They plug it in at home.

**Full-disk encryption stops them completely.** The drive is ciphertext and the key is not on it. This is what the checkbox is for, and it works.

### Incident 2: a password is leaked

An engineer's laptop has malware, and it has a connection string for the production database. The attacker connects and types:

```sql
SELECT name, pan_number, income FROM customers;
```

**They get every row, in clear text.** Look at why. The database reads the encrypted disk, **decrypts it automatically** and answers the query, because that is its job. To the database, this is an ordinary authenticated client.

**Disk encryption did nothing.** The same is true of an SQL injection bug, of an over-privileged analyst and of a compromised app server.

### Incident 3: a backup is exposed

Every night, a job runs `pg_dump` and uploads the result to a storage bucket. One day the bucket's permissions are misconfigured and it is publicly readable.

The dump was produced **by the database, as a query.** So it contains clear text. **Every customer's PAN number is now a file on the internet**, however encrypted the database's disk was. (Backup storage usually has its own at-rest encryption, and that does not help either: the storage service decrypts for anyone it believes is allowed to read, and it believes the public is.)

### So what did the checkbox protect?

| Threat | Disk encryption helps? |
|---|---|
| Stolen or improperly discarded hardware | **Yes** |
| Leaked database password | **No** |
| SQL injection | **No** |
| Curious employee with query access | **No** |
| Exposed `pg_dump` | **No** |

It is worth having, and it addresses **one** row. The general principle: **encryption protects data only from people who cannot get the system to decrypt it for them.**

### Encrypt the sensitive fields themselves

For the small number of columns that would be disastrous to leak, the application encrypts the value **before** it sends it to the database:

```python
ct = crypto.encrypt(customer.pan_number)
db.execute("INSERT INTO customers (name, pan_enc) "
           "VALUES (%s, %s)", (customer.name, ct))
```

The key lives with the application, in a proper key service, **and the database never has it.** Run the incidents again:

- Leaked database password: the `SELECT` returns `pan_enc = \x9fa21c...`. **Useless**
- Exposed backup: the dump contains the same ciphertext. **Useless**
- A compromised application server that can use the key: **still bad.** Say so. No single measure covers everything

### What it costs, and so what to choose

Application-level encryption has real prices:

- **You cannot search or sort** on an encrypted column in the ordinary way. `WHERE pan_number = ?` needs extra design, commonly a separate column with a keyed hash of the value
- **You must manage keys**, including rotating them, which is the next step
- **Losing the key loses the data**, permanently

So you do not encrypt everything this way. **Classify the data first:**

| Data | Treatment |
|---|---|
| Product names, prices | Disk encryption is plenty |
| Names, emails | Disk encryption plus tight access control |
| **PAN, bank account numbers, health records, ID documents** | **Field-level encryption** |
| Passwords | **Not encrypted at all.** Hashed, so that nobody, including you, can recover them |
| Card numbers | **Do not store them.** Let the payment provider hold them and keep a token |

The last row is the best security measure on the page. **Data you do not have cannot leak.**

### Reading the diagram

A new box: backups, labelled "plain copy". That label is incident 3. Follow the arrow from the database to it and ask what travels along that arrow today.

### What an interviewer will push on

*"Our database is encrypted at rest, so PII is safe. Agree?"* No, and say why with one scenario: anyone who can query the database, including through a leaked credential or injection, sees plaintext. Then propose field-level encryption for the most sensitive columns, least-privilege access and keeping card data out entirely.

> **New words**
> - **Encryption at rest:** encrypting stored data, commonly at the disk or volume level.
> - **Field-level encryption:** encrypting individual values in the application before they are stored.
> - **PII:** personally identifiable information.
> - **Tokenisation:** replacing a sensitive value with a reference issued by a system that holds the real value.

### Check yourself

**1. An attacker exploits an SQL injection bug in a system with full-disk encryption. What do they see?**
Plaintext. The database decrypts data to answer queries, including theirs.

**2. How should passwords be stored: encrypted or hashed?**
Hashed, with a slow salted algorithm. Encryption is reversible by whoever has the key, and there is no need ever to recover a password.

## 3
### The question that follows immediately

We decided that the application encrypts PAN numbers with a key. **Where do we keep the key?**

Try the obvious places:

- **In the code.** Then it is in git, on every laptop and in every clone, for ever
- **In an environment variable.** Better. It is still readable by anyone who can inspect the process, and it tends to get printed into logs
- **In the database, next to the data.** This is taping the safe's combination to the safe door. The backup now contains both

And a second problem hides behind the first. Say there is **one key** and 50 million rows encrypted with it. A year later, policy says rotate keys annually, or an engineer who knew it has left. **You would have to read, decrypt, re-encrypt and rewrite 50 million rows.** In practice this means the key never gets rotated.

### A key to lock the keys

The standard answer solves both, and the idea is one you already use. Think of a hotel: **each room has its own key, and the room keys are kept in a locked cabinet behind reception.**

Two kinds of key:

- **A data key**, or DEK, encrypts the actual data. There are many of them, for example one per customer.
- **A master key**, or KEK for key encryption key, encrypts **only the data keys.** There is one, and it lives inside a **key management service**, a KMS, such as AWS KMS or Google Cloud KMS. **It never leaves that service.**

And the data key is stored **in the database, next to the data, encrypted by the master key.** That sounds like the mistake above, and it is fine, because without the KMS the stored data key is itself just ciphertext.

This is **envelope encryption.** The data is sealed with one key, and that key is sealed in an envelope with another.

### Follow a write

1. The service needs to store a PAN for customer 7
2. It asks the KMS: **"give me a new data key"**
3. The KMS returns two things: the data key, and **the same data key encrypted by the master key**
4. The service encrypts the PAN with the data key
5. It stores **the ciphertext and the encrypted data key** in the row
6. It discards the plain data key from memory

```
customers
id | pan_enc      | dek_enc
 7 | \x9fa21c...  | \x44b0e7...    ← both useless on their own
```

### Follow a read

1. The service loads the row
2. It sends `dek_enc` to the KMS: **"unwrap this, please"**
3. **The KMS checks that this service is allowed to**, logs the request and returns the data key
4. The service decrypts the PAN

In code, the shape is small:

```python
def decrypt_pan(row):
    dek = kms.decrypt(row.dek_enc)
    return aes_gcm_decrypt(dek, row.pan_enc)
```

(Use a well-reviewed library for the actual cryptography. Writing your own is how subtle, total failures happen.)

### Look at what this gives you

- **A stolen database or backup is useless.** It has ciphertext and encrypted keys, and no master key
- **Rotating the master key is cheap.** You re-encrypt the small data keys, or simply let the KMS keep old versions for unwrapping while new keys use the new version. **The 50 million PANs are not touched**
- **Access is controlled in one place.** Only the customer service's identity may call `decrypt`. The analytics service cannot, whatever it reads from the database
- **Every decryption is logged.** "Who read customer PANs last week?" has an answer, and a sudden jump from 2,000 unwraps an hour to 2 million is an alert worth having

### The costs

- **The KMS is now on your read path.** It adds milliseconds, has request quotas and must be available. Services commonly cache unwrapped data keys in memory for a few minutes
- **Losing the master key loses everything.** Managed services protect it well and make deletion slow and deliberate. Guard the permission to schedule its deletion
- **A service that is allowed to decrypt can be abused**, if it is compromised. Narrow permissions and alerting on volume limit the damage

### Reading the diagram

A new box: KMS, labelled "KEK never leaves", with the service's arrow to it reading "unwrap DEK". And look at the backups box: its label has changed from "plain copy" to **"still encrypted"**. That change of two words is what the step achieved.

### What an interviewer will push on

*"Explain envelope encryption."* Three sentences: data is encrypted with a data key, the data key is encrypted by a master key held in a KMS and the encrypted data key is stored beside the data. Then give one consequence, such as that rotating the master key does not require re-encrypting the data.

> **New words**
> - **KMS:** key management service. A service that holds master keys and performs operations with them under access control.
> - **DEK:** data encryption key. The key that encrypts the data itself.
> - **KEK:** key encryption key. The master key that encrypts data keys.
> - **Envelope encryption:** encrypting data with a data key and encrypting that key with a master key.
> - **Key rotation:** replacing a key with a new one on a schedule or after suspected exposure.

### Check yourself

**1. The encrypted data key is stored in the same row as the data. Why is that safe?**
It can only be decrypted by the master key, which stays inside the KMS. A copy of the database does not include it.

**2. You must rotate the master key and have a billion encrypted rows. Do you re-encrypt the rows' data?**
No. Only the data keys are wrapped by the master key. The data itself stays as it is.

## 4
### The other kind of secret

So far the secrets were keys for data. There is a second kind that causes even more incidents, because every service has them: **credentials.** The database password, the payment provider's API key, the token for the SMS gateway.

### How they leak

Here is the single most common way. A developer is testing the SMS integration at 7 pm:

```python
TWILIO_KEY = "SK8f3a91c2..."   # TODO move to env
```

It works. They commit it, along with the feature. In review, someone says "please move that to config". They do, in a second commit, and the file looks clean.

**The key is still in git history.** It is in every clone, every fork and every CI cache. If the repository is or ever becomes public, automated scanners find keys in public commits **within minutes**, and somebody starts sending SMS at your expense.

Other routes, all ordinary:

- A `.env` file committed by accident
- A connection string in an error message, shipped to a logging service
- A credential baked into a Docker image, which anyone who can pull the image can read
- A password pasted into a chat channel during an incident
- A shared password that an employee still knows a year after leaving

### The rule when one does leak

This deserves to be a reflex:

> **A secret that has been exposed is compromised. Rotate it. Then clean up.**

The order matters. Deleting the commit, rewriting history or making the repository private **does not un-expose anything.** Someone may already have copied it. The only action that helps is making the old value stop working: issue a new one, deploy it and revoke the old one. Then look at the provider's logs for use you do not recognise.

### A better arrangement

Secrets belong in a **secrets manager**: HashiCorp Vault, AWS Secrets Manager, Google Secret Manager or similar. The service fetches what it needs at runtime.

```python
creds = secrets.get("loans-service/sms")
client = SmsClient(api_key=creds["api_key"])
```

Nothing sensitive is in the repository or the image. Access is granted per service, **every read is logged** and a value can be changed in one place.

### But how does the service prove who it is?

The sharp question. To read a secret from the manager, the service must authenticate to the manager. **With what? Another secret?** That would only move the problem.

The answer is **workload identity.** The platform the service runs on vouches for it: the cloud knows that this container is running as the role `loans-service`, and gives it a short-lived, automatically rotated token saying so. The secrets manager trusts the cloud's statement. **There is no first password to store anywhere.** In AWS these are IAM roles, and every major cloud has the equivalent.

### Better still: credentials that expire by themselves

A database password that has been the same for four years is known by an unknowable number of people and machines. Secrets managers can do something much better: **create a new database user on demand, valid for an hour.**

```
09:00  loans-service asks Vault for database access
       → user v-loans-8f3a, password ..., expires 10:00
10:00  that user is deleted automatically
09:55  the service fetches its next one
```

Now replay the leak. A credential that appears in a log at 9:30 **is worthless by 10:00.** Nobody has to notice for the damage to be limited. These are **dynamic secrets**, and they are what "1-hour DB creds" on the diagram means.

### A short list of habits

| Habit | Because |
|---|---|
| Secret scanning in CI and before commit | Catches the 7 pm mistake while it is free to fix |
| `.env` in `.gitignore` from the first commit | |
| **A separate credential per service and per environment** | A leaked staging key cannot touch production, and you know who leaked it |
| **Least privilege** | The reporting service's database user cannot `DELETE` |
| Never log headers or connection strings | Logs are read by many people and kept for years |
| Offboarding revokes access | And shared passwords get rotated |

### Reading the diagram

A new box: secrets manager, labelled "1-hour DB creds". The service gets its database password from there and the password has a lifetime shorter than a working morning.

### What an interviewer will push on

*"You discover an AWS access key was committed to a public repo two hours ago. First three actions?"* Revoke or deactivate the key now. Check the audit logs for what it was used for in those two hours and contain anything it created. Then replace it with a role or a secrets manager entry and add scanning. Removing it from git comes after all of that.

> **New words**
> - **Secrets manager:** a service that stores credentials and hands them to authorised callers, with auditing.
> - **Workload identity:** an identity issued to a running service by its platform, used in place of a stored password.
> - **Dynamic secret:** a credential generated on demand with a short lifetime.
> - **Least privilege:** granting only the permissions a component actually needs.

### Check yourself

**1. A developer committed an API key and removed it in the next commit. Is the problem solved?**
No. It is still in the history. Revoke the key and issue a new one.

**2. How does a service authenticate to the secrets manager without storing a password for it?**
With a workload identity: a short-lived credential that the platform issues to it based on what it is.

## 5
### A request that is harder than it sounds

A customer of the lending app closes their account and writes: *"Under data protection law, please delete all my personal data."*

That is a reasonable request and, in many places, a legal right. So you write `DELETE FROM customers WHERE id = 7`. **Now count where their data still is.**

- The primary database. *Deleted*
- **Three read replicas.** Deleted within seconds
- **Nightly backups for the last 35 days.** 35 complete copies
- **Point-in-time recovery logs**
- The **data lake**, where events were archived raw
- The **search index**
- **Kafka**, for as long as its retention lasts
- An analyst's export from June

To truly delete them, you would have to open 35 backup files and remove rows from each. **Backups are designed specifically so that things cannot be removed from them.** This is a real engineering problem.

### Turn the problem around

We cannot reach every copy of the data. But suppose every one of those copies is **encrypted with a key that belongs to this customer alone.** Then we do not need to reach the copies at all.

**Destroy the key.**

This is **crypto-shredding.** It follows directly from envelope encryption in step 3, with one decision added: the data key is **per customer.**

### Follow it

At signup, customer 7 is given their own data key, `DEK-7`. Every sensitive field about them is encrypted with it, **before** it is written anywhere: to the database, to events, to the lake.

```
database      pan_enc:     9fa2...   (under DEK-7)
backup, Nov   pan_enc:     9fa2...   (under DEK-7)
data lake     income_enc:  71c0...   (under DEK-7)

key store     DEK-7: present
```

They ask to be deleted. You do the ordinary deletions where you can, **and you delete `DEK-7`.**

```
database      (row removed)
backup, Nov   pan_enc:     9fa2...   unreadable
data lake     income_enc:  71c0...   unreadable

key store     DEK-7: destroyed
```

The November backup still physically contains `9fa2...`. **No person or system on earth can turn it back into a PAN number.** One small deletion reached every copy, including ones you had forgotten existed.

### The conditions for it to work

It is a strong technique and it has requirements, which are worth stating because they are where implementations fail:

- **It must be designed in from the start.** Data written in plaintext before you introduced it is not covered
- **All copies must hold ciphertext.** One unencrypted log line with their PAN, or a search index built from decrypted values, survives the shredding
- **The key store must not itself keep the key in long-lived backups.** Otherwise restoring a backup of the key store brings them back
- **Cached plaintext keys must expire**, promptly
- **Derived data needs thought.** An aggregate like "average loan size in Pune" is fine. A row in a feature store about them is not
- **Some data may have to be kept.** Lending and tax law often require transaction records for years. So deletion is per category, decided with legal

And whether key destruction counts as erasure for a given law is a question for your lawyers. Engineers should know the technique and not promise the legal conclusion.

### The other question to have an answer for

The diagram's last note says: *say who can decrypt, and how that access is audited.* It is the question that turns a list of technologies into a security design. For the lending app, a good answer is a small table:

| Who | Can read a PAN? | How |
|---|---|---|
| The customer service, in production | Yes | Workload identity, KMS unwrap, logged |
| A support agent | **Last four characters only** | Through an API that masks it, logged with their name |
| An analyst | **No** | Gets de-identified data |
| An on-call engineer, in an emergency | With approval | Time-limited access, two-person approval, alert on use |
| Someone with a stolen backup | **No** | They have ciphertext |

If you can fill in that table for a system, you understand its security. If nobody can, that is the finding.

### Know the limits

End with honesty, which interviewers reward. All of this does not protect against:

- **A compromised service that is allowed to decrypt.** Narrow its permissions and alert on unusual volume
- **An application bug that shows the data to the wrong user.** That is authorisation
- **A person being phished.** That needs phishing-resistant MFA
- **Data already copied out** before you revoked anything

### The answer in thirty seconds

> "TLS on every hop including internal ones. Disk encryption everywhere, plus field-level envelope encryption for PAN and bank details, with per-customer data keys wrapped by a KMS key that only the customer service can use. Credentials come from a secrets manager via workload identity and are short-lived. Erasure is handled by deleting the customer's data key, which also covers backups. Support sees masked values and every decrypt is audited."

### Reading the diagram

The full system. Play the three incidents from step 2 against it: a stolen disk, a leaked database password and an exposed backup. Then play a fourth: a customer asks to be forgotten. Point at the box that handles each.

### What an interviewer will push on

*"How do you delete a user's data from immutable backups?"* Crypto-shredding with per-user keys, designed in from the start, plus a bounded backup retention period as a second line. Mention that plaintext copies in logs or search indexes would defeat it, and how you keep them out.

> **New words**
> - **Crypto-shredding:** rendering data permanently unreadable by destroying the key that encrypts it.
> - **De-identified data:** data from which identifying details have been removed or replaced.
> - **Masking:** showing only part of a sensitive value, such as the last four digits.

### Check yourself

**1. You delete a user's data key and their email address still appears in last month's application logs in plain text. Is crypto-shredding broken?**
For that data, yes. It only covers copies that were encrypted with their key. Sensitive values must be kept out of logs.

**2. Why per-customer data keys and not one data key for the whole table?**
Destroying a shared key would make every customer's data unreadable. A per-customer key can be destroyed for one person alone.

**3. What single question best summarises whether a system's encryption design is any good?**
Who can decrypt this data, by what path, and how would we know if they did?
