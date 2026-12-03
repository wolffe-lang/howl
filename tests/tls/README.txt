TLS reference projections and pure policy pairs

reference-policy.json preserves three successful curl 8.23.0 observations:
HTTP/2 prior knowledge with omitted selection, prior knowledge with ALPN
omitted, and a server selecting h2 despite an HTTP/1.1-only offer. The reference
exit remains0, stdout is exactly OK, stderr is empty and the ordered decoded
HTTP/2 request and encoded frame fields are retained. Do not change these
reference successes into refusals to match the policy.

These are field projections, not new captures: only argv's executable path,
producer timing/connection bookkeeping and other unselected fields are omitted.
argv_tail and each selected byte field are unchanged. source_record_sha256
identifies the original full result; projection_sha256 identifies the canonical
JSON projection (sorted keys, compact separators). The whole file is separately
pinned in tools/tls-policy-test. The tool also checks independent argv intent,
ordered fields, frame lengths and stale-output/rehashed-wrong-argv controls.
It does not independently decode HPACK or re-run the original TLS peer.

Beside each reference is an explicit PURE PROCESS policy expectation. The test
binary composes the internal module; it is not howl and performs no TLS or HTTP
exchange. Prior knowledge requires negotiated h2. The unoffered case injects a
known library illegal_parameter refusal, NOT a successful unoffered result or
an invented std type. All three process refusals are35 with empty stdout.

This is not evidence of zero application bytes on a live TLS connection. The
complete public TLS fixture, its new source identity, raw decrypted-byte counter,
strict-DNS std ALPN probe and fresh live reference/policy captures remain
unqualified here. No TLS parser, crypto dependency or third-party implementation
source is added. The generated fixture data and new test code use the project's
license. The actual howl CLI continues to refuse HTTPS/TLS options.

TLS identity/root/cache plan projections
plan_reference.json is another explicit field projection, not a fresh capture
under a newly promoted TLS fixture. It retains all twelve reviewed references'
argv tails, CA environment, raw stdout/stderr, ordered raw HTTP/1 requests and
ClientHello connection/SNI/ALPN fields. Source-result and projection digests are
separate. No private PKI key, timing normalization or library implementation
source is included. The project oracle pin and the full file bytes are checked.

Observed sequences: identical/case/CLI-to-bundle same-file use one connection;
different file paths (even a path synonym or identical DER), different indexed
directories and final-dot origin use two. Returning from dotted to the original
origin uses its original connection. Case-folded cache origin is NOT the same
operation as DNS reference normalization: the latter removes a final dot, the
cache key does not. Provenance is retained; the observed ordered CLI-to-bundle
same-file transition alone bridges it. Reverse/SSL_CERT_FILE and unresolved
source mixtures remain unqualified pending their own rows.

The three environment-directory/combined failures show exit60 for THOSE exact
inputs, not a general suppression/union/empty-component rule. An explicit empty
cacert argument is exit2. The new pure plans preserve unknown cases; they do not
load stores or scan directories, and a hash-shaped basename never grants trust.
FileAction distinguishes unread from invalid PEM; local_code0 is not TLS success.
All process rows inject planning facts. Actual CLI insecure/CA/routing flags
remain refused. This is not live TLS/cache acceptance or zero-wire-byte proof.
