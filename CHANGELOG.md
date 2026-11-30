# Changelog

All notable changes to the Juniper Mist SSR Troubleshooting Toolkit are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the
`VERSION` constant in the script.

## [Unreleased]

### Added
- New option `[9] Org-Wide Health Sweep` in the SSR HEALTH AND STATUS group: every site on one screen with SSRs
  connected / assigned, WAN ports down, peer paths down / degraded, unacknowledged critical alarms in the last 24
  hours, and a verdict: CRITICAL when an SSR is not connected (as in Option 4), ATTENTION when a WAN port is not
  up, a peer path is down or degraded, or a critical alarm is open, else OK (or NO SSR). Sorted worst first, then
  by name, with a count per verdict at the top. Choose all sites or problem sites only; exportable with `[E]`,
  where each row also carries the reason (for example `1 peer path(s) degraded`).
- Option 9 uses org-level requests only (sites, gateway inventory, gateway stats, one peer path search and one
  `GET /api/v1/orgs/{org_id}/alarms/search`), so its cost does not grow with the number of sites. It ends with
  the `API CALLS` footer. Options 1 to 3 are unchanged.
- New option `[10] Org Audit Log (Recent Changes)` in the COMPLIANCE AND REPORTING group: who changed what and
  when, from `GET /api/v1/orgs/{org_id}/logs`. Choose a window (default 24 hours, up to 7 days), all sites
  (Enter) or one site, and an optional text filter on the change, admin or site. Newest first, with the change
  message wrapped; exportable with `[E]` and followed by the `API CALLS` footer. At most 2,000 entries are read
  per run.
- Option 10 shows and exports only each entry's message, admin, site and time. The before/after configuration
  copies in audit entries, which can hold secrets, are never printed or exported.
- New option `[11] Firmware Compliance` in the COMPLIANCE AND REPORTING group: every SSR's firmware (assigned or
  not) against a target. Enter accepts the most common version in the org (the tool says so); an exact version or
  a minimum such as `>=6.3.0` can be typed instead. Versions are compared as numbers (`6.3.0-107.r1` is newer
  than `6.2.5-14.r2`, and `6.2.10` than `6.2.9`). Prints the versions in use with their share and a TARGET /
  OLDER / NEWER / MEETS MINIMUM mark, then the SSRs off target sorted by site (or every SSR on request). SSRs
  with no reported version are UNKNOWN and never count as compliant. Uses the org inventory and gateway stats
  only (three requests), with the `API CALLS` footer; exportable with `[E]`.
- New option `[12] Recent Reboots` in the SSR HEALTH AND STATUS group: connected SSRs whose uptime is below a
  window (Enter = 24 hours, 1 to 168), most recent boot first, with UPTIME, BOOTED AT (last seen minus uptime),
  STATUS and FIRMWARE. Assigned SSRs that are not connected cannot report uptime, so they are listed separately as
  NOT REPORTING with their last-seen time. Missing, zero or invalid uptime is UPTIME UNKNOWN, never a reboot, and
  an uptime exactly equal to the window does not count. Org-level requests only (three), with the `API CALLS`
  footer; exportable with `[E]`.
- New option `[13] BGP Neighbor Status` in the SSR HEALTH AND STATUS group, from
  `GET /api/v1/orgs/{org_id}/stats/bgp_peers/search`: pick a site (filtered with `site_id`) or ALL, then all
  neighbors or problems only. Each neighbor shows SSR, neighbor address, remote AS, state, uptime, received / sent
  routes and VRF, grouped by site with problem sites first and not-established neighbors at the top. ESTABLISHED
  is healthy, every other state is a problem, and a missing state is UNKNOWN. Summary counts, the `API CALLS`
  footer and `[E]` export.

## [3.0.3] - 2026-11-29

### Changed
- HTTP 429 (rate limit): retries now wait for the time Mist sends in `Retry-After` (whole seconds or an HTTP
  date, kept between 1 and 30 seconds) instead of the fixed 1 / 2 / 4 s backoff, which stays the fallback when
  the header is missing or unreadable.
- A dropped connection or a timeout is retried once after 2 seconds. A second failure ends with a one-line
  `could not reach Mist` error. TLS certificate and proxy errors are never retried.
- Every retry now prints one line saying why and for how long, for example
  `Mist rate limit hit, waiting 4s (retry 1 of 3) ...`, `Mist server error 503, waiting 2s (retry 1 of 3) ...` or
  `Connection to Mist lost (Timeout), retrying in 2s (retry 1 of 1) ...`. A site-scan counter on screen is
  cleared first, so nothing is overprinted. Output is unchanged when no retry happens.

### Added
- Options 4 to 8 end with `API CALLS: n` (requests sent, retries included), and a note when one run uses 20% or
  more of Mist's default limit of 5,000 calls per hour. Options 1 to 3 are unchanged.
- Site settings are kept in memory for 5 minutes per site, so options 1, 2, 3 and 8 run again within a session
  without re-reading every site. Output is unchanged; errors are never cached and nothing is written to disk.

### Maintenance
- Source re-wrapped so no line is over 100 characters, with a test that keeps it that way. The parsed code is
  identical to before, so behavior is unchanged.
- CI: actions updated to their current Node 24 releases (checkout v7, setup-python v7, cache v6), which clears the
  Node 20 deprecation warnings. Added pip caching, a `pyflakes` lint step and a coverage report on the 3.13 job.

### Documentation
- Operator runbook rebuilt for 3.0.3: retry notices, API call count, settings cache, Python 3.6 support and current
  error messages.
- Repository polish: `CONTRIBUTING.md` with the read-only rule and the other project rules, GitHub issue templates
  for bugs and feature requests (with a reminder never to paste tokens or real site data), and a CI status badge
  in the README.
- `docs/sample-output` is regenerated from the current release, and the test suite now fails when those files or
  the README excerpts drift from real output (`UPDATE_SAMPLES=1` rewrites them).

## [3.0.2] - 2026-11-29

### Fixed
- CSV export: cells that start with a tab or a carriage return are now neutralized as well as cells that
  start with `=`, `+`, `-` or `@`.
- CI: the test matrix runs on Ubuntu 24.04, so the Python 3.9 job runs again.

## [3.0.1] - 2026-11-29

Hardening release. Reports are unchanged for normal Mist data.

### Fixed
- Python 3.6: non-ASCII site or device names no longer crash the program when the terminal uses a C/POSIX
  locale (common over SSH); unprintable characters are shown as `?`.
- Options no longer stop on unexpected API data: a site settings response that is not a JSON object, list
  fields (MACs, hostnames, IPs) returned as other types, or non-numeric timestamps. The affected site is
  reported and the scan continues.

### Added
- Verified on CPython 3.6.15 with requests 2.27.1, the last requests release that supports Python 3.6.
  A start-up check exits with a clear message on older Python versions.
- Main menu safety net: any unexpected error prints a one-line message and returns to the menu instead of
  ending the session with a traceback.
- Robustness tests: HTTP 401/403/404/429/500 on every endpoint, and randomized malformed payloads, for every
  option.

## [3.0] - 2026-11-29

Feature release. Options 1 to 3 are unchanged in behavior and output, except that Option 1's
invalid-address hint now uses a generic example IP (10.1.2.3).

### Added
- **Option 4, SSR health snapshot by site**: status, model, serial, firmware, uptime, last seen, management IP,
  CPU/memory, every WAN port with state and address, and an OK / ATTENTION / CRITICAL verdict.
- **Option 5, device lookup** by serial, MAC address (any common format) or hostname, including devices not
  assigned to a site.
- **Option 6, alarms and recent events** for a site or a single SSR, with a 1 to 168 hour window.
- **Option 7, WAN peer path status** for one site, or organization-wide DOWN and DEGRADED paths.
- **Option 8, config drift check** of site variables against a reference site or a baseline JSON file.
- **Export (E)** of the last report to CSV or JSON, with spreadsheet-formula protection and no overwrites.
- Site picker for the new options: site number, part of the name, or a full list.
- `MistClient.search()` for Mist search endpoints; pagination links are only followed on the configured host.
- Mocked-API regression test suite and GitHub Actions workflow.
- Operator runbook (PDF) and example baseline file.

### Changed
- Main menu grouped by task and defined in one place (`MENU`).
- Gateway inventory merge split into `merged_gateways()` so device lookup can include unassigned devices.
- Full source documentation: header with environment variables, endpoint table, status values, section
  summaries and inline comments.

### Fixed
- The endpoint list in the source header now includes `GET /api/v1/sites/{site_id}/devices/{device_id}`, which
  Option 3 already used.
- The source layout list in the header now matches the section banners.

## [2.0]

### Changed
- Option 3 prints the associated SITE ID and EVIDENCE on separate lines, avoiding long lines in narrow
  terminal windows. All other behavior is unchanged.

## [1.9]

### Fixed
- Option 3 reads WAN network Users from the Mist API `tenants` field (shown as "Users" in the Mist GUI).
  Earlier releases looked for `user` / `users` and could falsely report no users. Tenant addresses are shown
  when present.
