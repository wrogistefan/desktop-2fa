# Contract provenance and updates

The adjacent specification is a byte-for-byte copy of the Git source blob:

| Property | Value |
| --- | --- |
| Repository | `https://github.com/wrogistefan/desktop-2fa-watch` |
| Source path | `docs/transfer/desktop-2fa-transfer-v0.3.md` |
| Reviewed source commit | `ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7` |
| Last specification change | `e4fe0359e8c87ce4a92ee46f319768169a80129d` |
| Retrieved | 2026-11-28 |
| SHA-256 of source and copy | `7283fdffeb6471dcb55bfbc892a2a1cecf69415b9f434f5bcd384ea3c14ebced` |
| Encoding | UTF-8, LF; no checkout newline conversion (`-text` attribute) |

[Pinned source](https://github.com/wrogistefan/desktop-2fa-watch/blob/ff387fb6aaf3fa4316d4f10de3d0b6a24a7521d7/docs/transfer/desktop-2fa-transfer-v0.3.md).
The local Watch working copy has CRLF on this machine and therefore a different
file hash. Copy the Git blob, not platform-normalized editor text. The copy was
compared with the GitHub raw contents at the reviewed commit.

## Precedence

v0.3 defines the wire/cryptographic contract. Later accepted Watch decisions
implement encrypted receipts in Watch v2 with explicit local migration consent;
they do not change Desktop storage. The Watch README's owner amendment of
2026-11-13 permits code/CI work before physical/paired acceptance, without
weakening final gates. This Desktop task likewise authorizes code/CI only;
physical tests need a separately prepared environment. The current Desktop
direction selects Textual as the only transfer interface; future CLI reuse is
an architectural provision, not a new command.

Local plans belong in separate documents. Do not edit the imported contract to
remove historical status, replace cryptography, or silently reconcile a disputed
requirement. Watch's pending question about broader bidi restrictions is not an
approved extension: use the literal Cc/U+202D/U+202E interpretation and shared
vectors until an explicit contract clarification. Escalate contradictions or
changes to cryptography, sessions, formats, product scope or data-loss behavior.

## Controlled update procedure

1. Check both repositories' status, HEADs and relevant instructions. Preserve
   local edits; never pull/reset a dirty Watch checkout to obtain the source.
2. Obtain the specification blob at an explicit reviewed commit. Compare bytes,
   SHA-256 and textual diff with this copy. A matching document title is not
   evidence of identical content.
3. Review later accepted decisions, implementation and evidence separately.
   Record changed roles, schemas, bounds, native pins and compatibility effects.
4. If the contract changes, coordinate both repositories with explicit approval
   where required. Import the complete new source unchanged in a reviewed PR;
   update this manifest, architecture, shared vectors and acceptance ledger.
5. Repeat affected interoperability/platform/security checks before claiming
   support. Never infer a wire version from the document or vault version.

Copies do not synchronize automatically. Neither repository is a runtime
dependency of the other. Routine check:

```powershell
Get-FileHash -Algorithm SHA256 docs/transfer/desktop-2fa-transfer-v0.3.md
git diff --check
```

The expected hash above is over bytes, not a hash of rendered Markdown. CI and
future fixture provenance must also verify the committed blob hash.
