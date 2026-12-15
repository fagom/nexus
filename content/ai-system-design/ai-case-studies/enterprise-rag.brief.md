### What this is about
A company assistant searches internal documents. The worst bug is not a poor answer but showing salary bands to someone who may not see them. Permissions apply **before** anything reaches the model.

### What you need to know
- Each document lists the **groups** allowed to read it; each user belongs to groups.
- Sets help: `a & b` is non-empty when they share one.
- Filter first, then take the top `k`; the other way round can return too few.
- Deleted documents and revoked access must take effect at once.

### What you'll do
Run the first cell for three documents and three users. Then do both tasks.

## Task 1
Write `search(user, query, k=2)`: ids of the documents the user may read, most similar to the query first, at most `k`. An unknown user, or one with no groups, gets nothing.

**Check expects** no leak, and two results for Asha even though one document is hidden from them.

## Task 2
Write `retrieve(chunks, user_groups, deleted, k)`, where each chunk is `(score, doc_id, acl, text)`.

Going from highest score, skip deleted documents, those whose `acl` shares no group with the user (an empty `acl` means nobody), and documents already used. **Return** up to `k` texts.
