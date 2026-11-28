# Incoming retained-credential authentication (T05, partial)

`pairing.authenticate_resume` accepts only RESUME with the original sid/wid and
profile. The caller must already have closed the old socket, joined old stream
operations and disconnected the still-live native authenticated context. It
never creates another PAKE context, requests a code or obtains a new credential.
Native `start_tls` requires the disconnected state and performs full new TLS,
not TLS session resumption. RESUME_OK is public preflight, not authentication.

The initial complete RESUME uses a five-second deadline from original socket
reservation, capped by original session expiry. After a matching frame, a
synchronous controller callback applies the serialized session's two-attempt/
two-second spacing policy. Rejecting an unrelated preflight or a disallowed
attempt closes that candidate without taking the original credential. The
caller remains responsible for ending its original owner if policy ends the
session. This permits rejecting an unauthenticated stranger without replacing
the retained participant or silently starting PAKE.

After acceptance, native ownership moves out of the previous object. RESUME_OK
has a five-second write limit and the remaining exchange shares one 15-second
absolute budget, bounded by original expiry. Workers and ciphertext pumping
use the same full-handshake gate as the initial attempt. A failed accepted TLS
attempt closes the transferred context; it does not claim another resumable
credential. Cancellation and expiry close the retained/transferred owner too.
As with initial authentication, Python cannot kill an in-flight native call;
the socket closes immediately while cleanup joins it.

An owner being closed no longer exposes a channel eligible for RESUME. It
retains a private cleanup reference if scheduling cleanup fails, permitting a
later close attempt. Callers must serialize closure/reconnection and cancel
any in-progress authentication task on lock/end; closing only an old owner
after ownership has moved cannot close the new one.

Returning a new authenticated owner permits only subsequent HELLO/READY/STATUS
under the existing pure session policy. It does not permit immediate OFFER,
another batch or automatic replay. UNKNOWN is not proof that nothing was saved;
explicit retry must use the exact frozen bytes and digest. The session/controller
must preserve original lifetime, generation identities and receipt outcomes.

Synthetic tests cover identity/profile/order rejection before ownership transfer,
policy rejection without acknowledgment, missing/active/expired old owners,
fresh TLS without PAKE, cancellation, native failure and single ownership cleanup.
The real-CABI loopback gate performs initial authentication, explicit disconnect,
new TCP, fragmented RESUME and full new TLS with the same native credentials.
It sends no accounts and does not exercise Watch consent/storage or STATUS.

The known shared-core close-notify failure and product JNI disconnect binding
gates remain open in T03. A retained Python object does not prove a native
credential survived a fatal read. Tests deliberately use controlled abrupt
disconnect, not an unverified close-notify recovery path. Complete controller,
Textual, distribution and T07 adversarial/physical/paired acceptance remain open.
