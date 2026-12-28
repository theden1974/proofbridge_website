# The knowledge signature: a store of knowledge, the way Bitcoin is a store of value.

Every version of the UX lens is fixed, public by its fingerprint, signed with my own key and anchored in Bitcoin. Anyone can check it. Nobody has to trust me.

Iteration 1, 2026-12-06. The status below is rebuilt from https://proofbridge.nl/knowledge.json at every release step.

## Why

AI reads what was written down. What was written down gets copied, changed and corrected without a trace. When my knowledge goes into your AI, you should be able to see which version it was, who stands behind it, since when it exists, and that nobody changed it since.

Bitcoin solved that for money: a fixed record that anyone can check, secured by proof of work, owned by whoever holds the keys. The knowledge signature uses the same tools for knowledge: a fingerprint per version, a signature with my own key, a timestamp anchored in Bitcoin.

It does not prove that the knowledge is right. It proves what it is, who stands behind it and since when. Whether it is right, you find out by using it.

## Side by side

| Bitcoin, a store of value | The lens, a store of knowledge | What the door does |
|---|---|---|
| A block: a fixed set of transactions with its hash | A version: one fixed text with its fingerprint | lens vN, the SHA-256 of the text |
| Each block names the block before it | Each record names the fingerprint of the version before it | the knowledge record: previous version |
| The mempool: sent, not confirmed yet | A candidate: made, not released yet | lane T (test) and lane A (acceptance), behind a login |
| Confirmation: in the chain | Release: the fingerprint is public before the text is served | commit, deploy the door, seal the text |
| Nodes check, nobody has to trust | Anyone checks what is served against the fingerprint | every load names its fingerprint; the door's status lists them all |
| Proof of work makes rewriting the past expensive | A Bitcoin timestamp proves the record existed at that block | OpenTimestamps, anchored in a Bitcoin block |
| Not your keys, not your coins | Not your keys, not your knowledge | each record signed with my Nostr key, kept in my own signer |
| A block explorer | Open records | knowledge.json, the record files, the Nostr articles, the public repository |
| Lightning: small payments, no account | Pay per use, in sats | L402 for agents; sessions for people, the first ones free |
| An address | A connector address | one click, no sign-in, added to your own AI |
| A store of value: not inflated by issuing more | A store of knowledge: not changed in silence, every version kept | versions held side by side, the history public |

## A release, step by step

1. **The candidate**: A new text gets its fingerprint, the SHA-256 of every byte. Why: One byte different is a different text. Without a fingerprint you cannot point at what you tested. It stands for: Knowledge as a fixed object.
2. **Test, lane T**: I load the candidate the way any user loads the lens, and read my own material with it. Why: What counts is what a user gets, not what I hope they get. It stands for: Audit through use.
3. **Accept, lane A**: The exact text that passed the test is placed for acceptance. Nothing else can be released. Why: What I accept is what goes out, byte for byte. It stands for: One text through the whole street.
4. **Commit**: The fingerprint, the change note and the fingerprint of the proof of fact go into the door's public code. Why: Once the fingerprint is public, nobody can swap the text afterwards, me included. It stands for: Promise before reveal.
5. **The public record**: The change lands in the public repository. Why: A history that cannot be rewritten in silence. It stands for: The ledger.
6. **Deploy the door**: The door with the new commitment goes live. It keeps serving the previous version. Why: The promise is in production before the text is. It stands for: Commitment first.
7. **Seal**: The text is placed where the door serves it from. The door serves it only when its SHA-256 matches the public fingerprint. Why: The text stays private; the proof stays public. It stands for: Private text, public proof.
8. **Read back**: The door's status is read: the new version, its fingerprint, who gets it. Why: Don't trust a script that says OK. Look. It stands for: Don't trust, verify.
9. **Timestamp**: The record of the version is stamped with OpenTimestamps. Why: It proves the record existed at that moment and cannot be dated back. It stands for: Bitcoin's proof of work as a clock.
10. **Sign**: The record is published as a Nostr article from my own key. Why: It proves it is me, without a platform in between that can lose or change it. It stands for: Not your keys, not your knowledge.
11. **Anchor**: Hours later the timestamp is upgraded: from sent to the calendars, to inside a Bitcoin block. Why: From a promise to a proof anyone can check against Bitcoin. It stands for: Confirmation.
12. **Be found**: The listings for AIs and agents carry the current version. Why: A store of knowledge nobody can find is a drawer. It stands for: Open access.

## Where it stands now

| Version | Committed | Fingerprint | Served | Signed | Bitcoin timestamp |
|---|---|---|---|---|---|
| v4 | 2026-11-25 | `a89b7355868ec4449f1b10ac3be4453aec067b7a04adea7fdf09757eeb8f165f` | held | 2026-11-29 | Bitcoin block 978121 |
| v5 | 2026-12-03 | `e6b9dc42dfb6657e8856f7ad7ca7d68ba5ef47b4e213bf0bf9723ee60b0ad394` | held | 2026-12-06 | Bitcoin block 979011 |
| v6 | 2026-12-05 | `42b4a0aa294aa592795e96b209b6a07eec3e53878618494b9759fba91fedde27` | held | 2026-12-05 | Bitcoin block 978939 |
| v7 | 2026-12-28 | `d6cc01013ef42e98e1f9a486a26e3a1eb430067fc4decfa16501d5aa579b3e2c` | served now |  | stamped, waiting for its Bitcoin block |

## Where the comparison stops

- One door, one owner. Bitcoin has thousands of nodes and no owner. Here the checking is open to everyone; the serving goes through one door that I run.
- The text is private. Anyone can check that what the door serves matches the public fingerprint. Reading the text itself takes a load.
- The timestamp proves time, not truth. It shows the record existed at that block, not that the patterns are right.
- The proof of fact stays in the back end. Its fingerprint is public, so the claim is pinned down, but not open to everyone to inspect.
- Field work is not proof of work in the cryptographic sense. What the two share is effort that makes the result hard to fake, not a computation.

## Check it yourself

1. Ask your AI to load the lens. The load names the version and its fingerprint. Compare it with the table on this page and with /knowledge.json.
2. Open the record of that version under /proof/ and compute its SHA-256. It equals record_file_sha256 in /knowledge.json.
3. Open the Nostr article of the record. It is signed by the key that /.well-known/nostr.json names for dennis@proofbridge.nl.
4. Drop the record file and its .ots on opentimestamps.org. It names the Bitcoin block that attests it.
5. Every change to the door and to the records is in the public repository: https://github.com/theden1974/proofbridge_website

## Iterations

- 1, 2026-12-06: First version: the process named, Bitcoin side by side, the twelve steps of a release with their reason, the status per version read from knowledge.json at every build, where the comparison stops, how to check it yourself.

Records: https://proofbridge.nl/knowledge.json · How to check: https://proofbridge.nl/proof/ · For agents: https://proofbridge.nl/agents/
