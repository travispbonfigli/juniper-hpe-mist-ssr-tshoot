# Roadmap

Planned work for the Juniper Mist SSR Troubleshooting Toolkit. Items are worked top to bottom within the current
milestone. When an item ships, tick it (`[x]`) and add the commit or release number.

**Ground rules for every item**

- The toolkit stays 100% read-only: HTTPS `GET` only, through `MistClient.get()`. An item that would need any
  other method is out of scope.
- Configuration stays in `MIST_HOST`, `MIST_ORG_ID` and `MIST_API_TOKEN`. The token is never stored or printed.
- One Python file, `requests` as the only dependency, Python 3.6 or later.
- Options 1 to 3 keep byte-identical output unless a change is explicitly approved.
- Every user-facing change updates the script header changelog, `CHANGELOG.md`, the README and the sample output,
  and comes with tests against the mocked API.
- Items marked **(decision)** need the maintainer's call before work starts.

Size: **S** = under an hour, **M** = a few hours, **L** = a day or more.

---

## 3.0.3 - Polish and maintenance

No new menu options, and reports stay the same for normal data.

- [x] **Honor Mist rate-limit waits (S).** *(3.0.3)* On HTTP 429, wait for the `Retry-After` time Mist sends (capped at 30 s)
  instead of the fixed 1 / 2 / 4 s backoff.
- [x] **Retry dropped connections (S).** *(3.0.3)* Retry a connection error or timeout once, as is already done for 5xx.
- [x] **Retry notices (S).** *(3.0.3)* One line for every retry (rate limit, server error, dropped connection)
  saying why and how long, without overprinting the site-scan counter.
- [x] **API call counter (S).** *(3.0.3, options 4 to 8 only)* Print `API CALLS: n` in each report footer, and warn when one run would use a large
  share of the Mist hourly limit.
- [x] **Settings cache (M).** *(3.0.3, 5-minute expiry)* Options 1, 2, 3 and 8 fetch site settings one site at a time. Keep one cache per menu
  session so repeat lookups are instant.
- [x] **Sample output refresh (S).** *(3.0.3)* `docs/sample-output` still shows v3.0. Regenerate it and add a test that fails
  when it drifts from real output.
- [x] **Source tidy-up (S).** *(3.0.3)* Bring the ~65 source lines over 100 characters under 100, with a test that enforces it.
- [x] **CI tidy-up (S).** *(3.0.3)* Current Node 24 actions (checkout v7, setup-python v7, cache v6; checkout
  v4 still ran on Node 20), pip caching, a `pyflakes` step and a coverage report.
- [x] **Runbook refresh (M).** *(3.0.3)* Rebuild the PDF runbook for 3.0.x: Python 3.6 support, the error safety net, CSV safety
  and current sample output.
- [x] **Repository polish (S).** *(3.0.3)* Issue templates, a `CONTRIBUTING.md` that states the read-only rule, a CI badge.

## 3.1 - Faster root cause

New read-only reports that answer "what changed?" and "is it the WAN or the router?".

- [x] **Org-wide health sweep (M).** *(option [9], unreleased)* New option: every site in one table with SSRs connected / disconnected, WAN
  ports down, peer paths down and critical alarms. The start-of-shift view.
- [x] **Org audit log (M).** *(option [10], unreleased)* `GET /api/v1/orgs/{org_id}/logs`: who changed what and when, filtered by site, device
  or time window.
- [x] **Firmware compliance (S).** *(option [11], unreleased)* SSR firmware versions across the org, flagged against a target version.
- [x] **Recent reboots (S).** *(option [12], unreleased)* SSRs with uptime under 24 hours, with last-seen time.
- [x] **BGP neighbor status (M).** *(option [13], unreleased)* `GET /api/v1/orgs/{org_id}/stats/bgp_peers/search`: state, uptime and prefixes
  per SSR.
- [ ] **WAN port flap history (S).** Port up/down timeline for one site or SSR over a chosen window.
- [ ] **Ticket summary [T] (S).** Turn the last report into a short block to paste into a ticket.
- [ ] **Site variable regex search (S).** Search variable names or values by pattern across sites.

## 3.2 - Operator experience and scale

- [ ] **WAN SLE summary (M).** Gateway health, WAN link health and application health scores for a site.
- [ ] **Template drift (M).** Compare a site against its gateway template, not just against another site.
- [ ] **Template and network mapping (S).** Which gateway template, WAN networks and site group each site uses.
- [ ] **Adaptive org-wide scans (M).** Faster scans that slow down automatically when Mist rate-limits.
- [ ] **Watch mode (S).** Re-run options 4 or 7 every N seconds with changes marked, until Enter is pressed.
- [ ] **Optional color (S).** OK / ATTENTION / CRITICAL in color on supporting terminals; off with `NO_COLOR` or
  when output is redirected.
- [ ] **Saved profiles (S).** Named host and org ID pairs. The token is never stored.
- [ ] **Multi-org support (M).** Switch between orgs the token can see, for MSP-style NOCs.
- [ ] **Device config viewer (M).** Read-only view of one SSR's config, and a diff of two SSRs.

## 4.0 - Packaging (decision)

- [ ] **pip package (M) (decision).** A `mist-ssr-tshoot` command installable with pip. Open question: does this end
  the single-file rule, or ship alongside the single file?
- [ ] **HTML report export (M).** A self-contained HTML report for tickets and email.

## Not planned

- **Non-interactive command-line flags.** Deliberately left out (decision 2026-11-29). Revisit only on request.
- **CSV export header.** CSV stays a plain table for Excel; JSON exports carry the run details
  (decision 2026-11-29).
- **Anything that writes to Mist** (acknowledging alarms, rebooting devices, changing config). The toolkit is
  read-only by design.

---

## How a "run improvement" cycle works

1. Sync with GitHub: `main` is clean and the last CI run passed.
2. Take the next unticked item. If it is marked **(decision)**, ask and stop.
3. Build it with tests, within the ground rules above. Test on Python 3.6 and the newest Python.
4. Scan for secrets and for anything that should not be public. Stop and report if anything is found.
5. Update `CHANGELOG.md` under *Unreleased* and tick the item here.
6. When tests and scans pass, push one commit (no force push) and wait for CI on 3.6, 3.9, 3.11 and 3.13.
   Fix or revert if anything fails.
7. Report what changed and what is next. When a milestone is complete, propose the version bump, tag and GitHub
   Release; tag only after a yes.
