// Developer-only hostile peer. All inputs are synthetic; never log wire/key data.
#include "core.h"
#include <openssl/bio.h>
#include <openssl/curve25519.h>
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/mem.h>
#include <openssl/ssl.h>
#include <array>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
void require(bool condition) {
  if (!condition) throw std::runtime_error("profile gate assertion failed");
}
struct Bob {
  uint64_t handle = 0;
  ~Bob() { d2fa_close(handle); }
};
struct Secret {
  std::array<uint8_t, SPAKE2_MAX_KEY_SIZE> bytes{};
  ~Secret() { OPENSSL_cleanse(bytes.data(), bytes.size()); }
};
using Id = std::array<uint8_t, 16>;
std::vector<uint8_t> context(const char *prefix, const Id &sid, const Id &wid) {
  std::vector<uint8_t> bytes(prefix, prefix + std::strlen(prefix));
  bytes.insert(bytes.end(), sid.begin(), sid.end());
  bytes.insert(bytes.end(), wid.begin(), wid.end());
  return bytes;
}
std::string hex(const Id &id) {
  std::string result;
  for (uint8_t value : id) {
    result += "0123456789abcdef"[value >> 4];
    result += "0123456789abcdef"[value & 15];
  }
  return result;
}
enum class Mode {
  Valid, ValidNativeClient, MissingAlpn, WrongAlpn, ExtraAlpn, X25519, P384,
  ImporterSid, TranscriptOrder, PskIdentity, MissingPskSelection
};
bool valid(Mode mode) { return mode == Mode::Valid || mode == Mode::ValidNativeClient; }
int select_alpn(SSL *, const uint8_t **out, uint8_t *length,
                const uint8_t *in, unsigned size, void *) {
  constexpr char protocol[] = "desktop2fa-transfer/1";
  if (size != sizeof(protocol) || in[0] != sizeof(protocol) - 1 ||
      std::memcmp(in + 1, protocol, sizeof(protocol) - 1))
    return SSL_TLSEXT_ERR_ALERT_FATAL;
  *out = in + 1;
  *length = static_cast<uint8_t>(sizeof(protocol) - 1);
  return SSL_TLSEXT_ERR_OK;
}
// Mutate only the plaintext ServerHello, before any encrypted flight. This
// tests mandatory PSK selection, not certificate verification or Finished.
int remove_psk_selection(std::array<uint8_t, 16384> &wire, int count) {
  require(count >= 49 && wire[0] == 22 && wire[5] == 2);
  const size_t record = (static_cast<size_t>(wire[3]) << 8) | wire[4];
  const size_t hello = (static_cast<size_t>(wire[6]) << 16) |
                       (static_cast<size_t>(wire[7]) << 8) | wire[8];
  require(record >= 44 && record + 5 <= static_cast<size_t>(count) && hello + 4 == record);
  size_t cursor = 43;
  const size_t sid_size = wire[cursor++];
  cursor += sid_size + 3;  // legacy session ID, cipher suite, compression
  require(cursor + 2 <= record + 5);
  const size_t lengths = cursor;
  const size_t extensions = (static_cast<size_t>(wire[cursor]) << 8) | wire[cursor + 1];
  cursor += 2;
  require(cursor + extensions == record + 5);
  while (cursor + 4 <= record + 5) {
    const unsigned type = (static_cast<unsigned>(wire[cursor]) << 8) | wire[cursor + 1];
    const size_t size = (static_cast<size_t>(wire[cursor + 2]) << 8) | wire[cursor + 3];
    require(cursor + 4 + size <= record + 5);
    if (type == 41) {  // RFC 8446 pre_shared_key / selected_identity
      require(size == 2 && extensions >= 6);
      std::memmove(wire.data() + cursor, wire.data() + cursor + 6,
                   static_cast<size_t>(count) - cursor - 6);
      const auto put16 = [&](size_t at, size_t value) {
        wire[at] = static_cast<uint8_t>(value >> 8);
        wire[at + 1] = static_cast<uint8_t>(value);
      };
      put16(3, record - 6);
      wire[6] = static_cast<uint8_t>((hello - 6) >> 16);
      put16(7, (hello - 6) & 0xffff);
      put16(lengths, extensions - 6);
      // Feed ONLY this ServerHello. A rejection must not be caused by an
      // encrypted record/Finished using the intentionally changed transcript.
      return static_cast<int>(record + 5 - 6);
    }
    cursor += 4 + size;
  }
  require(false);  // Missing or malformed source extension is a harness failure.
  return 0;
}
void run(Mode mode) {
  const bool native_client = mode == Mode::ValidNativeClient || mode == Mode::MissingPskSelection;
  const Id sid{1}, wid{2};
  const std::array<uint8_t, 8> code{'1','2','3','4','5','6','7','8'};
  Bob bob;
  bob.handle = d2fa_create(native_client ? 0 : 1, sid.data(), sid.size(), wid.data(), wid.size(),
                          code.data(), code.size());
  require(bob.handle != 0);
  auto mine = context("desktop2fa-transfer/1|D2FA-SPAKE2-BSSL1|watch|", sid, wid);
  auto theirs = context("desktop2fa-transfer/1|D2FA-SPAKE2-BSSL1|desktop|", sid, wid);
  if (native_client) mine.swap(theirs);
  bssl::UniquePtr<SPAKE2_CTX> pake(SPAKE2_CTX_new(native_client ? spake2_role_bob : spake2_role_alice,
      mine.data(), mine.size(), theirs.data(), theirs.size()));
  require(pake != nullptr);
  std::array<uint8_t, 32> a{}, b{};
  auto &peer_message = native_client ? b : a;
  auto &native_message = native_client ? a : b;
  size_t size = 0;
  require(SPAKE2_generate_msg(pake.get(), peer_message.data(), &size, peer_message.size(),
                             code.data(), code.size()) == 1 && size == a.size());
  require(d2fa_message(bob.handle, native_message.data(), native_message.size()) == 32);
  require(d2fa_finish(bob.handle, peer_message.data(), peer_message.size()) == 1);
  Secret key;
  require(SPAKE2_process_msg(pake.get(), key.bytes.data(), &size, key.bytes.size(),
                            native_message.data(), native_message.size()) == 1 && size == 64);
  pake.reset();
  // Binding mutations happen only after a normal, matching PAKE exchange.
  // They do not change the five correct-imported-PSK TLS profile cases.
  Id importer_sid = sid, identity_wid = wid;
  if (mode == Mode::ImporterSid) importer_sid[0] ^= 1;
  if (mode == Mode::PskIdentity) identity_wid[0] ^= 1;
  auto importer = context(
      "desktop2fa-transfer/1|D2FA-SPAKE2-BSSL1|watch-client|desktop-server|",
      importer_sid, wid);
  const auto &first = mode == Mode::TranscriptOrder ? b : a;
  const auto &second = mode == Mode::TranscriptOrder ? a : b;
  importer.insert(importer.end(), first.begin(), first.end());
  importer.insert(importer.end(), second.begin(), second.end());
  const auto identity = "d2fa-transfer/1/" + hex(sid) + "/" + hex(identity_wid);
  bssl::UniquePtr<SSL_CREDENTIAL> credential(SSL_CREDENTIAL_new_pre_shared_key(
      key.bytes.data(), size, reinterpret_cast<const uint8_t *>(identity.data()),
      identity.size(), EVP_sha256(), importer.data(), importer.size()));
  OPENSSL_cleanse(key.bytes.data(), key.bytes.size());
  require(credential != nullptr);
  bssl::UniquePtr<SSL_CTX> ctx(SSL_CTX_new(TLS_method()));
  require(ctx != nullptr);
  require(SSL_CTX_set_min_proto_version(ctx.get(), TLS1_3_VERSION) == 1);
  require(SSL_CTX_set_max_proto_version(ctx.get(), TLS1_3_VERSION) == 1);
  require(SSL_CTX_set_num_tickets(ctx.get(), 0) == 1);
  SSL_CTX_set_session_cache_mode(ctx.get(), SSL_SESS_CACHE_OFF);
  SSL_CTX_set_options(ctx.get(), SSL_OP_NO_TICKET);
  if (native_client) SSL_CTX_set_alpn_select_cb(ctx.get(), select_alpn, nullptr);
  bssl::UniquePtr<SSL> tls(SSL_new(ctx.get()));
  require(tls != nullptr && SSL_add1_credential(tls.get(), credential.get()) == 1);
  uint16_t group = SSL_GROUP_SECP256R1;
  if (mode == Mode::X25519) group = SSL_GROUP_X25519;
  if (mode == Mode::P384) group = SSL_GROUP_SECP384R1;
  require(SSL_set1_group_ids(tls.get(), &group, 1) == 1);
  SSL_set_early_data_enabled(tls.get(), 0);
  if (mode != Mode::MissingAlpn) {
    std::string protocol = mode == Mode::WrongAlpn ? "invalid-profile" : "desktop2fa-transfer/1";
    std::vector<uint8_t> alpn{static_cast<uint8_t>(protocol.size())};
    alpn.insert(alpn.end(), protocol.begin(), protocol.end());
    if (mode == Mode::ExtraAlpn) alpn.insert(alpn.end(), {1, 'x'});
    require(SSL_set_alpn_protos(tls.get(), alpn.data(),
                              static_cast<unsigned>(alpn.size())) == 0);
  }
  bssl::UniquePtr<BIO> input(BIO_new(BIO_s_mem())), output(BIO_new(BIO_s_mem()));
  require(input != nullptr && output != nullptr);
  BIO_set_mem_eof_return(input.get(), -1);
  BIO *incoming = input.get(), *outgoing = output.get();
  SSL_set_bio(tls.get(), input.release(), output.release());
  if (native_client) SSL_set_accept_state(tls.get()); else SSL_set_connect_state(tls.get());
  require(d2fa_tls_start(bob.handle) == 1);
  bool client_done = false, client_failed = false, server_done = false;
  std::array<uint8_t, 16384> wire{};
  size_t total = 0;
  bool mutated = false;
  for (int step = 0; step < 128; ++step) {
    if (!client_done && !client_failed) {
      ERR_clear_error();
      const int result = SSL_do_handshake(tls.get());
      const int error = result == 1 ? SSL_ERROR_NONE : SSL_get_error(tls.get(), result);
      client_done = result == 1;
      client_failed = error != SSL_ERROR_NONE && error != SSL_ERROR_WANT_READ &&
                      error != SSL_ERROR_WANT_WRITE;
    }
    while (BIO_pending(outgoing) > 0) {
      int count = BIO_read(outgoing, wire.data(), static_cast<int>(wire.size()));
      require(count > 0);
      if (mode == Mode::MissingPskSelection && !mutated) {
        require(BIO_pending(outgoing) == 0);
        count = remove_psk_selection(wire, count);
        mutated = true;
      }
      total += static_cast<size_t>(count);
      require(total <= 262144);
      require(d2fa_tls_feed(bob.handle, wire.data(), static_cast<size_t>(count)) == count);
    }
    const int server = d2fa_tls_step(bob.handle);
    if (server == -1) {
      require(!valid(mode));
      require(mode != Mode::MissingPskSelection || mutated);
      // Check rejection before calling APIs whose misuse can itself kill a handle.
      require(d2fa_tls_drain(bob.handle, wire.data(), wire.size()) == -1);
      require(d2fa_tls_start(bob.handle) == -1);
      require(d2fa_tls_read(bob.handle, wire.data(), wire.size()) == -1);
      require(d2fa_tls_write(bob.handle, wire.data(), 1) == -1);
      return;
    }
    server_done = server == 1;
    require(!server_done || valid(mode));
    while (true) {
      const int count = d2fa_tls_drain(bob.handle, wire.data(), wire.size());
      require(count >= 0);
      if (count == 0) break;
      total += static_cast<size_t>(count);
      require(total <= 262144);
      require(BIO_write(incoming, wire.data(), count) == count);
    }
    if (server_done && client_done) {
      require(valid(mode));
      constexpr uint8_t marker[] = "synthetic-profile-control";
      require(SSL_write(tls.get(), marker, static_cast<int>(sizeof(marker))) ==
              static_cast<int>(sizeof(marker)));
      const int count = BIO_read(outgoing, wire.data(), static_cast<int>(wire.size()));
      require(count > 0);
      require(d2fa_tls_feed(bob.handle, wire.data(), static_cast<size_t>(count)) == count);
      require(d2fa_tls_read(bob.handle, wire.data(), wire.size()) ==
              static_cast<int>(sizeof(marker)));
      require(std::memcmp(wire.data(), marker, sizeof(marker)) == 0);
      return;
    }
  }
  require(false);  // Client failure, timeout or setup errors never count as rejection.
}
}  // namespace
int main() {
  const char *current = "initialization";
  const char *stage = "control";
  try {
    struct Case {
      Mode mode;
      const char *name;
    };
    const Case cases[] = {{Mode::MissingAlpn, "missing ALPN"},
                          {Mode::WrongAlpn, "wrong ALPN"},
                          {Mode::ExtraAlpn, "extra ALPN"},
                          {Mode::X25519, "X25519 only"},
                          {Mode::P384, "P384 only"},
                          {Mode::ImporterSid, "importer session ID"},
                          {Mode::TranscriptOrder, "importer transcript order"},
                          {Mode::PskIdentity, "imported PSK identity"},
                          {Mode::MissingPskSelection, "ServerHello without PSK selection"}};
    for (int campaign = 0; campaign < 5; ++campaign) {
      for (const auto &test : cases) {
        current = test.name;
        stage = "control before";
        const Mode control = test.mode == Mode::MissingPskSelection ?
            Mode::ValidNativeClient : Mode::Valid;
        run(control);
        stage = "negative";
        run(test.mode);
        stage = "control after";
        run(control);
      }
    }
    std::puts("PASS: 25 profile, 15 binding, 5 missing-PSK-selection rejections; 90 controls");
    return 0;
  } catch (const std::exception &) {
    std::fprintf(stderr, "FAIL: TLS profile gate: %s (%s; no secret diagnostics)\n",
                 current, stage);
    return 1;
  }
}
