# Authenticated native application framing (T05, partial)

`desktop_2fa.transfer.stream.Stream` operates on the socket/native owner returned
by initial authentication. It sends no data at construction and never creates
a native context, chooses a peer, loads a library or starts PAKE. Native read
and write state gates remain authoritative; application availability cannot be
inferred from TCP, PAKE or discovery success.

An authenticated native close_notify is classified as transport loss only when
the adapter reports `NativeDisconnected` after successful credential retention.
Other native failures remain fatal. This does not renew session deadlines or
confirm a save; see the [coordinated lifecycle update](native-lifecycle-update.md).

One complete-frame reader and one writer may run concurrently on one event
loop. Additional readers/writers get static BUSY errors without replacing the
operation already in flight. Every native operation runs in a joined worker,
serialized by one lock. Ciphertext output has one ordered drain/write owner;
input has one bounded receive/feed owner. Generation counters prevent two
waiting operations from feeding the same received bytes twice. No background
reader, unbounded queue or extra persistent task is created.

Outgoing application schemas/direction are validated, then the original payload
bytes are length-framed unchanged. Larger frames are split into chunks of at
most 16384 bytes. Output is drained through deadline-bound socket backpressure
between writes. Native write zero means WANT, never consumption: the adapter's
`retry_write` retains the identical native pointer and length until full chunk
consumption. A native partial count is rejected. Application reads wait while
that buffer is pending; ciphertext feed/drain remains possible to unblock it.

Incoming native read zero means more progress/input, never socket EOF. A
four-byte length prefix must specify 1..262144 before body allocation/read.
The complete frame is checked against the Watch application schema/direction;
session identity, receipt partition, order and outcome remain T04/controller
responsibilities. Coalesced following bytes are preserved in a bounded
one-native-chunk plaintext cache. Controlled cache/body buffers are overwritten
on cleanup, without promising erasure of immutable Python/native copies.

Every read/write takes an absolute event-loop monotonic deadline. Prefix,
body, native operations, drain/feed and socket I/O share it; fragments never
renew it. The future controller must derive deadlines from the original
session and frame/review policy, run PING/ticks concurrently as required and
dispatch session effects in order. It must mark possible OFFER output as
uncertain before attempting a write and retain the exact frozen bytes for
STATUS-before-explicit-retry. Stream completion alone does not mean saved.

Errors carry static reasons only: transport, native, protocol, internal, closed
or busy. Fatal I/O closes the socket and clears controlled plaintext caches.
Cancellation closes the socket immediately and joins an in-flight native call;
Python cannot forcibly terminate that call. `aclose()` additionally joins
socket I/O/current native work. The controller still owns and must join its
outer reader/writer tasks. It must stop using a failed Stream.

Stream **does not disconnect or close the native credential**. After joining
its operations the owner must either close Authenticated on terminal end/lock,
or explicitly disconnect the still-live authenticated native channel for a
permitted retained-credential RESUME. Transport failure alone is not evidence
that the native context survived. Native/protocol/internal failure must not
be represented as a resumable credential. Pending native plaintext is cleared
by native disconnect/close, not by closing only this stream/socket. The known
shared-core close-notify/JNI gates remain open; no reconnect guarantee is added.

Tests use a synthetic identity-native model to exercise fragmented/coalesced
frames, a multi-chunk 50-account offer, pending writes requiring output/input,
concurrent read/write, busy guards, wrong direction, prefix bounds, partial
native consumption, deadlines, cancellation and redacted error reasons.
`native/tools/check_stream.py` separately composes real loopback sockets,
initial native TLS, HELLO, a large synthetic OFFER and matching RESULT against
an Alice C ABI peer. It checks exact bytes and digest; no Watch UI, consent,
storage commit or receipt durability is exercised. These are synthetic tests,
not a paired Watch demonstration or real-secret acceptance.

T05 still requires the complete session/discovery/manual-mode controller,
fresh full-TLS RESUME and terminal resource ownership. Textual, compiler-free
packaging and T07 physical/adversarial acceptance remain separate open work.
