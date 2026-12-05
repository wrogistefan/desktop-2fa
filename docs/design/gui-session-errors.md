# GUI session boundaries and error recovery — #123

This task directly supports the Windows v1.0 release. One branch and PR cover
the consolidated review, targeted fixes, regressions and documentation. No new
screen, visual design, session policy, format, cryptography or network behavior
is introduced. Existing localized messages and approved controls are reused.

## Repository review and implementation order

The desktop shell is in `app/window.py`; the integrated vault window is in
`app/vault_window.py`. `VaultSession` owns background authenticated operations;
`AccountsPanel` and `QrImportForm` own clipboard and image workers separately.
Earlier feature tests already cover late results, stale writes and failed I/O.
The missing failure boundaries were thread startup in those two auxiliary
workers and explicit clipboard image access.

1. Review session, clipboard, QR and backup lifetimes and existing regressions.
2. Release worker payload references and busy state when thread startup raises;
   normalize clipboard image-read failures without exposing diagnostics.
3. Verify retry with synthetic inputs, then run all GUI regressions and quality
   checks. Record actual results in the PR and issue.
4. Deliver a standalone preview for maintainer validation before merge.

## Threat review and compatibility

Worker-start exceptions can otherwise leave controls permanently busy and retain
a code or QR image longer than necessary. An image clipboard provider can raise
on the GUI thread. Fixed existing messages contain these failures without
printing raw exceptions, paths, provisioning URIs or generated codes. Failed
startup clears the owner reference, releases the payload reference and schedules
the unused Qt worker for deletion. Retry is explicit; nothing is automatically
written or copied. Existing account preview is reset before starting a new QR
attempt, including a failed attempt.

Clipboard reads may enter platform code. Session availability is checked again
after reading or an exception, so a lock during the call cannot start decoding
or redisplay an error. Regressions inject a nested lock for both outcomes.

The write path, authentication, fixed five-minute monotonic inactivity rule and
generation invalidation remain unchanged. No migration or Watch standard update
is needed. CLI/Textual and historical fixtures are untouched. All source files
remain compatible with Python 3.11.

Lock releases the GUI session and clears input/rows, invalidating stale results.
It cannot forcibly interrupt an executing KDF, filesystem call, image decoder or
clipboard setter. Close retains owners until workers finish. A write already
in progress may publish after a lock or close request. A durability failure after
publication means the outcome is uncertain; it does not mean rollback. Users
must reopen the destination and check before retrying. Clipboard history and
Python/Qt/OS memory copies cannot be guaranteed to be erased. This review is
not an audit and tests do not establish security.

## Regression map

| Boundary | Existing and added synthetic regressions |
| --- | --- |
| Authentication, invalid inputs, I/O, publication uncertainty | `test_gui_vault_session.py`: fixed failure identifiers/password release, tamper, missing/invalid files, pre-publication I/O and post-publication uncertainty |
| Manual/inactivity lock, close and late unlock/create | `test_gui_vault_forms.py`, `test_gui_vault_session.py`: blocked-worker event-loop ticks, generation invalidation, deferred close |
| Authenticated mutation, stale writes, safe recovery | `test_gui_add_account.py`, `test_gui_account_changes.py`: wrong passwords, conflicts, failed writes, retry and late-result rejection |
| Clipboard faults and lifecycle | `test_gui_accounts.py`: setter failure, worker-start failure with released code and retry, pending copy across lock/search/session replacement/close |
| QR faults and lifecycle | `test_gui_qr_import.py`: decoder errors, worker-start failure with released image and retry, clipboard read exception/retry, cancellation/lock/close and nested file-dialog lock |
| Backup export/restore | `test_gui_backups.py`: I/O failure, occupied targets, source revision conflicts, uncertain writes, idle locked restore and late-copy result rejection |
| Offline legal resource errors and queued focus | `test_gui_settings_about.py`: fixed loader errors/retry, navigation generations and parent lifetime |

Only temporary synthetic vaults, public test keys and injected failures are used.
GUI-only changes use the existing Windows GUI CI scope; core/security full-suite
and final release gates retain their existing policy. Native scaling/Narrator,
final installer and clean-host release acceptance remain separate release checks.
