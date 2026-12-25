# Changelog

## Unreleased

- Release archives carry `THIRD-PARTY-NOTICES`: the licences of the code every program built with wolf contains.

## 0.1.0 — 2026-12-24

The first release, and an experimental one: a command-line client for HTTP/1.1
and verified HTTPS, written in wolf. It takes a subset of curl's options and
aims to behave as curl 8.23.0 does for them. It is not a replacement for curl.

What it does:

- Fetches `http://` and `https://` URLs, streaming the body to stdout or a file.
  `howl --help` lists every option it accepts; any other curl option is refused
  by name, with exit 2, before a connection.
- HTTPS is TLS 1.3 only and always verified: the server's chain, its validity
  dates and its DNS name. A certificate that is expired, for another name or
  from an unknown issuer is exit 60, and no request is sent. There is no `-k`.
  Trust comes from `--cacert`, else `CURL_CA_BUNDLE`, else `SSL_CERT_FILE`, else
  the system's CA bundle.
- Ends an HTTPS body that has no stated length only at the server's TLS close
  message. If the connection just drops, the transfer fails with exit 56.
- Follows redirects with `-L`, retries with `--retry`, resumes with `-C`, asks
  for ranges with `-r`, posts data with `-d` and its relatives, and uploads with
  `-T`.
- Names and places files with `-o`, `-O`, `-J`, `--output-dir` and
  `--create-dirs`; expands URL globs; takes several URLs, option groups with
  `--next`, and config files with `-K` and the default `.curlrc`.
- Limits time with `--connect-timeout` and `-m`, and reuses connections, HTTPS
  ones included.
- Reports a transfer with `-w`, for the variables listed in `docs/WRITEOUT.md`.

Where it differs from curl on purpose (`docs/DIVERGENCES.md` has the full list):

- A download to a named file appears only when it is complete. A failed or
  interrupted transfer leaves an existing file as it was. A symbolic link as the
  destination is refused. Stdout, `-C` resume and `-D` header files are written
  as data arrives.
- `-L` does not follow a redirect from HTTPS to HTTP: exit 1, with no connection
  to the HTTP address.
- A resumed download whose 206 reply names no range exits 33, and a retry that
  would have to send stdin again exits 65; curl can report success in both cases.

What it does not do yet:

- HTTP/2, TLS 1.2, proxies, cookies, authentication options, decompression,
  multipart forms, parallel transfers, IPv6, and HTTPS to an IP address.
- `--connect-timeout` and `-m` do not bound the name lookup. A host name that
  does not resolve is not reported as one: it gives exit 56 and `Failure in
  receiving network data`, where curl exits 6.
- There is no progress meter and no `-v`.

The prebuilt archives are for Linux x86-64 (glibc 2.34 or later) and macOS 15 or
later on arm64. See Installing in the README.
