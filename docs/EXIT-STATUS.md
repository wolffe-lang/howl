# Exit status

Howl uses these statuses for its supported HTTP/1.1 and HTTPS subset. With
several transfers the last transfer decides the status, unless `--fail-early`
stops at the first failure or the command refuses an option before any
transfer. `-s` suppresses transfer diagnostics; `-sS` restores them. A nonzero
status does not imply that the command wrote nothing.

| Status | Meaning in howl | Comparison or witness |
|---:|---|---|
| 0 | Success, help or version. An HTTP error response is not itself a failed transfer without `-f`. | `first_light` captures and `tools/release-cli-test` |
| 1 | Unsupported protocol or HTTP version, or a malformed status code. An HTTPS-to-HTTP redirect is also refused with 1. | `tools/parser-test`; `tools/https-test` checks the intentional redirect difference |
| 2 | Bad, missing or refused option; recognized HTTPS input outside the supported subset. | `tools/release-cli-test`, `tools/policy-test`, `tools/https-test`; unsupported curl features need not fail in curl |
| 3 | Rejected URL or malformed glob. | `glob` and `redirect` captures |
| 7 | Could not connect. | `tools/connect-test`; does not promise curl's separate exit 6 for DNS failure |
| 8 | Malformed response such as an invalid Content-Length, or multiple Location fields on a followed redirect. | `first_light` and `redirect` captures |
| 18 | Response ended before its declared body or chunk stream finished. | `first_light` captures |
| 22 | HTTP status 400 or higher with `-f`. | `first_light` captures |
| 23 | Could not create, open or write output. | `output_dir`, `remote_name` captures and `tools/policy-test` |
| 26 | Could not open or read local input. | `upload` captures and `tools/policy-test` |
| 28 | Connect or transfer deadline expired. | `timeout` captures and `tools/connect-test` |
| 33 | The response cannot satisfy the requested resume offset. | `resume` captures and `tools/policy-test` |
| 35 | TLS handshake failed outside the explicitly recognized certificate-path failures. | TLS 1.2 refusal and policy rows; see [HTTPS](HTTPS.md) for limits on curl parity |
| 47 | Maximum followed redirects reached. | `redirect` captures and `tools/https-test` |
| 52 | Empty reply from the peer. | `first_light` captures and `tools/policy-test` |
| 55 | TLS send failure reported by the TLS diagnostic renderer. | TLS policy rows; not a promise that every socket write error is distinguishable |
| 56 | Receive failure, including malformed chunk framing or a TLS read failure. | `first_light` captures and TLS policy rows |
| 60 | TLS certificate verification failed. | `tools/https-test`: unknown issuer, wrong host, expired and not yet valid |
| 65 | A redirect or retry would need to send stdin a second time. | `upload` captures and `tools/policy-test` |
| 77 | No usable CA certificate bundle. | `tools/https-test` |

See [Deliberate differences](DIVERGENCES.md) for exact diagnostic differences
and [HTTPS](HTTPS.md) for verification and transport limits.

## Output files

Ordinary `-o` and `-O` downloads write to a private temporary sibling. The
completed file is flushed and installed only after the successful final
attempt. The default still replaces an existing writable regular file on
success; an interrupted or failed transfer leaves the old file untouched, or
leaves no final file when there was none. A symbolic link at the destination
is refused rather than followed; an existing directory is not replaced.
An atomic replacement changes the destination inode (other hard links still
name the previous file). Use a destination directory you trust; this is not a
power-loss guarantee for the filesystem's directory metadata. A process that
cannot clean up on termination may leave a hidden `.howl-part-*` sibling, not
partial data under the final name.

`--no-clobber` chooses another name instead of replacing: `out.1`, `out.2`, …,
or `image-1.jpg`, `image-2.jpg`, … for a name with an extension. Howl tries
through 9999, refusing rather than replacing an existing entry. The installed
name is reported by `%{filename_effective}`. `--clobber` restores replacement
and also allows overwriting a regular file named by `-OJ` from
Content-Disposition (which otherwise refuses a collision; the URL-derived
fallback follows the ordinary default). `--remove-on-error` is accepted and
is already the default policy for ordinary named bodies: it never removes a
pre-existing destination. `--continue-at` cannot combine with `--no-clobber`
or `--remove-on-error`.

Stdout (including `-o -`), `-D` header logging, and explicit `-C` resume stream
in place; they may keep bytes already written on failure. Resume is by offset,
not an integrity check. The explicit `/dev/null` and `/dev/full` sinks are
streaming devices, not files to replace.
