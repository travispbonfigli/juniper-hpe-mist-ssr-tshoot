<div align="center">

# Juniper Mist SSR Troubleshooting Toolkit

**A read-only command-line toolkit that gives NOC engineers fast, clear answers about Juniper Session Smart Routers (SSR) managed by Juniper Mist.**

[![Tests](https://github.com/travispbonfigli/juniper-hpe-mist-ssr-tshoot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/travispbonfigli/juniper-hpe-mist-ssr-tshoot/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.6%2B-0b1f3a?logo=python&logoColor=white)
![Read only](https://img.shields.io/badge/Mist%20API-GET%20only-0e9f8e)
![Dependencies](https://img.shields.io/badge/dependencies-requests-0b1f3a)
![License](https://img.shields.io/badge/license-MIT-0b1f3a)

[Features](#features) &middot; [Quick start](#quick-start) &middot; [Configuration](#configuration) &middot; [Sample output](#sample-output) &middot; [Runbook](docs/Mist_SSR_Toolkit_Runbook_v3.0.pdf) &middot; [Security](SECURITY.md)

</div>

---

## Why this exists

When an SSR site goes down or slows down, the first five minutes of the call are always the same questions:
*Where is this device? Is it online? Are its WAN links up? What changed? Does the site match our standard?*
Answering them in the Mist portal means a lot of clicking across pages.

This toolkit answers each of those questions with one menu choice, in a fixed-width report that is easy to read,
paste into a ticket or export to CSV. It is built for Tier 1 NOC and operations teams, and it **cannot change
anything**: every request it makes is an HTTPS `GET`.

## Features

| | Option | What it answers |
|---|---|---|
| **1** | Site variable lookup / reverse IPv4 lookup | Which sites define a variable, or which variables hold an IP address |
| **2** | Site variable report by site | Every variable at one site, all sites, or all connected sites |
| **3** | WAN network lookup by subnet | Which WAN network owns a subnet, its Users and VLAN, and which sites use it |
| **4** | SSR health snapshot | Status, firmware, uptime, last seen, CPU/memory and every WAN port, with an OK / ATTENTION / CRITICAL verdict |
| **5** | Device lookup | Find any SSR by serial, MAC (any format) or hostname, including unassigned inventory |
| **6** | Alarms and recent events | Unacknowledged alarms by severity and the latest gateway events, for a site or one SSR |
| **7** | WAN peer path status | UP / DEGRADED / DOWN for every peer path, with latency, loss, jitter and MOS, per site or org-wide |
| **9** | Org-wide health sweep | Every site on one screen, worst first: SSRs connected, WAN ports down, peer paths down or degraded and critical alarms. CRITICAL when an SSR is not connected; ATTENTION for any other finding |
| **12** | Recent reboots | Connected SSRs up for less than a window (default 24 hours), newest boot first with the boot time, plus assigned SSRs that are not reporting at all |
| **13** | BGP neighbor status | Every BGP neighbor of the SSRs at a site or org-wide, with remote AS, state, uptime, routes and VRF, problems first |
| **8** | Config drift check | Site variables against a reference site or a baseline file: missing, empty, invalid, placeholder values |
| **10** | Org audit log | Who changed what and when, org-wide or for one site, over up to 7 days, with a text filter. Shows the change message only, never before/after config |
| **11** | Firmware compliance | SSR firmware across the org against an exact target (default: the most common version) or a minimum such as `>=6.3.0`, with versions in use and the SSRs that are off target |
| **E** | Export | Save the last report as CSV or JSON for a ticket |

**Built for operators**

- Pick sites by number, by part of the name, or from a full list.
- Reports never guess: missing data is shown as `UNKNOWN` or `-`.
- Secret-looking site variables (`PASSWORD`, `SECRET`, `TOKEN`, `PSK`, ...) are always masked.
- One Python file with a single dependency. Nothing to install beyond `requests`.
- Runs on Python 3.6 through 3.13, verified by the test suite on each version.

## Quick start

```bash
# 1. Install the only dependency
python3 -m pip install -r requirements.txt

# 2. Point the toolkit at your Mist organization (see Configuration)
export MIST_ORG_ID="<your org id>"
export MIST_API_TOKEN="<your read-only token>"

# 3. Run
python3 template_ops_mist_ssr_tshoot_v3.0.py
```

If `MIST_ORG_ID` or `MIST_API_TOKEN` is not set, the toolkit asks for it at start-up. The token prompt is hidden.

## Configuration

The toolkit is configured with three environment variables.

| Variable | Required | Description |
|---|---|---|
| `MIST_HOST` | Optional | API address of your Mist cloud. Default `https://api.mist.com`. Must be `https://` with no path, for example `https://api.eu.mist.com`. |
| `MIST_ORG_ID` | Yes* | Your Mist Organization ID (Organization > Settings in the portal). |
| `MIST_API_TOKEN` | Yes* | A Mist API token. **Use a read-only Observer token.** |

\* Prompted for at start-up when not set.

<details>
<summary><b>Windows PowerShell</b></summary>

```powershell
$env:MIST_HOST      = "https://api.mist.com"
$env:MIST_ORG_ID    = "<your org id>"
$env:MIST_API_TOKEN = "<your read-only token>"
py template_ops_mist_ssr_tshoot_v3.0.py
```
</details>

<details>
<summary><b>Corporate proxy or TLS inspection</b></summary>

The standard `HTTPS_PROXY`, `NO_PROXY` and `REQUESTS_CA_BUNDLE` variables are honored.
</details>

## Sample output

All sample output in this repository comes from a mocked test organization with fictional sites, devices and
addresses.

<details open>
<summary><b>Main menu</b></summary>

```text
================================================================
 JUNIPER MIST SSR - NOC TROUBLESHOOTING TOOLKIT v3.0.3
 READ-ONLY / HTTPS GET ONLY
================================================================
 SITE VARIABLES AND NETWORKS
   [1] Site Variable Lookup / Reverse IPv4 Lookup
   [2] List All Site Variables by Site
   [3] WAN Network Lookup by IPv4 Subnet
 SSR HEALTH AND STATUS
   [4] SSR Health Snapshot by Site
   [5] Device Lookup (Serial / MAC / Hostname)
   [6] Alarms and Recent Events
   [7] WAN Peer Path Status
   [9] Org-Wide Health Sweep
   [12] Recent Reboots
   [13] BGP Neighbor Status
 COMPLIANCE AND REPORTING
   [8] Config Drift Check (Site Variables)
   [10] Org Audit Log (Recent Changes)
   [11] Firmware Compliance
   [E] Export Last Result (CSV / JSON)
----------------------------------------------------------------
   [Q] Quit
```
</details>

<details open>
<summary><b>Option 9: org-wide health sweep</b></summary>

```text
 ORG-WIDE HEALTH SWEEP | ALL SITES
 SITES: 5  |  CRITICAL: 2  |  ATTENTION: 2  |  OK: 0  |  NO SSR: 1
====================================================================================================
 SITE                                SSRs    WAN DOWN  PATHS DOWN/DEG  CRIT ALARMS  VERDICT
 ---------------------------------------------------------------------------------------------------
 DAL-BRANCH-02                       0/1     2         1 / 0           0            CRITICAL
 DEN-BRANCH-04                       0/1     0         0 / 0           0            CRITICAL
 ATL-BRANCH-01                       1/1     0         0 / 1           0            ATTENTION
 HQ-DATACENTER                       2/2     1         1 / 1           1            ATTENTION
 PHX-BRANCH-03                       0/0     0         0 / 0           0            NO SSR

 SSRs = connected / assigned. CRIT ALARMS = unacknowledged critical alarms, last 24h.
 CRITICAL = an SSR is not connected. ATTENTION = a WAN port is not up, a peer path is
 down or degraded, or a critical alarm is open. Options 4, 6 and 7 show the detail.
```
</details>

<details>
<summary><b>Option 4: SSR health snapshot</b></summary>

```text
 SSR HEALTH SNAPSHOT | HQ-DATACENTER
 SITE ID: 1f0e7a10-0003-4c3b-9a11-aa0000000003  |  SITE STATUS: CONNECTED  |  SSR COUNT: 2
====================================================================================================
----------------------------------------------------------------------------------------------------
 [1/2] HQ-DC-SSR-A                                                            STATUS : CONNECTED
----------------------------------------------------------------------------------------------------
   MODEL      : SSR1400                           SERIAL     : TX1022AF0003
   FIRMWARE   : 6.3.0-107.r1                      MAC        : 90ec77000003
   UPTIME     : 106d 12h 00m                      MGMT IP    : 10.255.0.11
   LAST SEEN  : 2026-11-29 12:59:48 (12s ago)
   CPU / MEM  : 29% / 62%
   WAN PORTS  : 2 UP / 1 NOT UP
     PORT            WAN NAME                STATE     ADDRESS
     -----------------------------------------------------------------------------------------------
     ge-0/0/0        MPLS-CORE               UP        172.16.0.2/30
     ge-0/0/1        DIA-PRIMARY             UP        192.0.2.34/29
     ge-0/0/2        DIA-SECONDARY           DOWN      -
   HEALTH     : ATTENTION - 1 WAN port(s) not up: ge-0/0/2
```
</details>

<details>
<summary><b>Option 13: BGP neighbors, all sites</b></summary>

```text
 BGP NEIGHBORS | ALL SITES
 NEIGHBORS: 5  |  ESTABLISHED: 3  |  NOT ESTABLISHED: 1  |  UNKNOWN STATE: 1
====================================================================================================

 SITE: DAL-BRANCH-02
 SSR               NEIGHBOR          REMOTE AS   STATE        UPTIME        RX/TX ROUTES   VRF
 ---------------------------------------------------------------------------------------------------
 DAL-BR02-SSR1     203.0.113.9       65001       UNKNOWN      -             - / -          default

 SITE: HQ-DATACENTER
 SSR               NEIGHBOR          REMOTE AS   STATE        UPTIME        RX/TX ROUTES   VRF
 ---------------------------------------------------------------------------------------------------
 HQ-DC-SSR-A       192.0.2.33        65001       ACTIVE       -             0 / 0          INTERNET
 HQ-DC-SSR-A       172.16.0.1        64512       ESTABLISHED  106d 11h 50m  1200 / 40      default
 HQ-DC-SSR-B       172.16.0.5        64512       ESTABLISHED  106d 11h 48m  1198 / 40      default

 SITE: ATL-BRANCH-01
 SSR               NEIGHBOR          REMOTE AS   STATE        UPTIME        RX/TX ROUTES   VRF
 ---------------------------------------------------------------------------------------------------
 ATL-BR01-SSR1     10.20.1.254       65020       ESTABLISHED  1h 28m        12 / 3         CORP

 ESTABLISHED is healthy; any other state is a problem. UNKNOWN = Mist sent no state.
```
</details>

<details>
<summary><b>Option 12: recent reboots, last 24 hours</b></summary>

```text
 RECENT REBOOTS | UP LESS THAN 24h
 SSRs: 6  |  REBOOTED: 1  |  NOT REPORTING: 2  |  UPTIME UNKNOWN: 0
====================================================================================================

 REBOOTED IN THE LAST 24h (most recent first)
 SITE                SSR                 UPTIME       BOOTED AT            STATUS      FIRMWARE
 ---------------------------------------------------------------------------------------------------
 ATL-BRANCH-01       ATL-BR01-SSR1       1h 30m       2026-11-29 11:29:26  CONNECTED   6.3.0-107.r1

 NOT REPORTING (cannot report uptime; may be down or still booting)
 SITE              SSR               STATUS        FIRMWARE        LAST SEEN
 ---------------------------------------------------------------------------------------------------
 DAL-BRANCH-02     DAL-BR02-SSR1     DISCONNECTED  6.2.5-5.r2      2026-11-29 10:45:00 (2h 15m ago)
 DEN-BRANCH-04     DEN-BR04-SSR1     UNKNOWN       6.2.5-5.r2      never
```
</details>

<details>
<summary><b>Option 10: org audit log, all sites, last 24 hours</b></summary>

```text
 ORG AUDIT LOG | ALL SITES
 WINDOW: last 24h (11-28 13:00 to 11-29 13:00)  |  CHANGES: 4
====================================================================================================
 TIME                 ADMIN                       SITE              CHANGE
 ---------------------------------------------------------------------------------------------------
 2026-11-29 12:49:59  Alex Example                HQ-DATACENTER     Updated site setting:
                                                                    RADIUS_SECRET
 2026-11-29 11:30:00  Sam Sample                  DAL-BRANCH-02     Assigned device DAL-BR02-SSR1 to
                                                                    site DAL-Branch-02
 2026-11-29 11:00:00  Alex Example                (ORG)             Updated gateway template
                                                                    BRANCH-SSR-STANDARD: port_config
                                                                    ge-0/0/1 changed from ISP-B-LTE
                                                                    to ISP-B-BROADBAND for every
                                                                    branch using this template
 2026-11-29 04:40:00  noc-automation@example.com  HQ-DATACENTER     Upgraded HQ-DC-SSR-B firmware to
                                                                    6.3.0-107.r1
```
</details>

<details>
<summary><b>Option 11: firmware compliance against the most common version</b></summary>

```text
 FIRMWARE COMPLIANCE | TARGET: 6.3.0-107.r1
 SSRs: 6  |  COMPLIANT: 3  |  NOT COMPLIANT: 2  |  UNKNOWN VERSION: 1
====================================================================================================

 VERSIONS IN USE
 FIRMWARE                        SSRs    SHARE    MARK
 ---------------------------------------------------------------------------------------------------
 6.3.0-107.r1                    3       50%      TARGET
 6.2.5-5.r2                      2       33%      OLDER
 UNKNOWN                         1       17%      UNKNOWN

 SSRs NOT ON THE TARGET
 SITE                    SSR                   MODEL      FIRMWARE          STATUS         RESULT
 ---------------------------------------------------------------------------------------------------
 DAL-BRANCH-02           DAL-BR02-SSR1         SSR120     6.2.5-5.r2        DISCONNECTED   OLDER
 DEN-BRANCH-04           DEN-BR04-SSR1         SSR120     6.2.5-5.r2        UNKNOWN        OLDER
 (UNASSIGNED)            TX1022AF0009          SSR120     UNKNOWN           UNKNOWN        UNKNOWN
```
</details>

<details>
<summary><b>Option 7: WAN peer paths, organization-wide problems only</b></summary>

```text
 WAN PEER PATHS | ALL SITES (DOWN / DEGRADED ONLY)
 PATHS: 7  |  UP: 3  |  DEGRADED: 2  |  DOWN: 2
====================================================================================================

 SITE: ATL-BRANCH-01
 ROUTER            WAN PORT   PEER ROUTER       PEER PORT  STATE     LATENCY  LOSS   JITTER  MOS
 ---------------------------------------------------------------------------------------------------
 ATL-BR01-SSR1     ge-0/0/1   HQ-DC-SSR-A       ge-0/0/1   DEGRADED  188ms    0.4%   12ms    4.0

 SITE: DAL-BRANCH-02
 ROUTER            WAN PORT   PEER ROUTER       PEER PORT  STATE     LATENCY  LOSS   JITTER  MOS
 ---------------------------------------------------------------------------------------------------
 DAL-BR02-SSR1     ge-0/0/0   HQ-DC-SSR-A       ge-0/0/2   DOWN      -        -      -       -

 SITE: HQ-DATACENTER
 ROUTER            WAN PORT   PEER ROUTER       PEER PORT  STATE     LATENCY  LOSS   JITTER  MOS
 ---------------------------------------------------------------------------------------------------
 HQ-DC-SSR-A       ge-0/0/2   DAL-BR02-SSR1     ge-0/0/0   DOWN      -        -      -       -
 HQ-DC-SSR-A       ge-0/0/1   ATL-BR01-SSR1     ge-0/0/1   DEGRADED  188ms    0.4%   12ms    4.0
```
</details>

Full examples for every option are in [`docs/sample-output`](docs/sample-output) and in the
[operator runbook](docs/Mist_SSR_Toolkit_Runbook_v3.0.pdf).

## Read-only guarantee

Every call to Mist goes through a single method, `MistClient.get()`, which calls `requests.Session.get()` and
nothing else. There is no code path that sends `POST`, `PUT`, `PATCH` or `DELETE`. The regression tests enforce
this by failing on any other HTTP method.

The only file the toolkit ever writes is an export the operator asks for with menu option `E`, on their own
computer. Existing files are never overwritten.

## Mist API endpoints used

| Endpoint (all `GET`) | Options |
|---|---|
| `/api/v1/orgs/{org_id}/sites` | 1-13 |
| `/api/v1/orgs/{org_id}/inventory?type=gateway` | 1-13 |
| `/api/v1/orgs/{org_id}/stats/devices?type=gateway&fields=*` | 1-13 |
| `/api/v1/sites/{site_id}/setting` | 1, 2, 3, 8 |
| `/api/v1/orgs/{org_id}/networks` | 3 |
| `/api/v1/orgs/{org_id}/gatewaytemplates` | 3, 5 |
| `/api/v1/sites/{site_id}/devices/{device_id}` | 3 |
| `/api/v1/sites/{site_id}/stats/devices?type=gateway` | 4 |
| `/api/v1/sites/{site_id}/alarms/search` | 6 |
| `/api/v1/sites/{site_id}/devices/events/search` | 6 |
| `/api/v1/orgs/{org_id}/stats/vpn_peers/search` | 7, 9 |
| `/api/v1/orgs/{org_id}/alarms/search` | 9 |
| `/api/v1/orgs/{org_id}/stats/bgp_peers/search` | 13 |
| `/api/v1/orgs/{org_id}/logs` | 10 |

When Mist rate-limits a request (HTTP 429), the toolkit waits the time Mist asks for (1 to 30 seconds) and
retries; server errors (HTTP 5xx) are retried after 1, 2 and 4 seconds, and a dropped connection or timeout is
retried once after 2 seconds. Each retry prints one line, so a pause never looks like a hang:

```text
 Mist rate limit hit, waiting 4s (retry 1 of 3) ...
 Mist server error 503, waiting 2s (retry 2 of 3) ...
 Connection to Mist lost (Timeout), retrying in 2s (retry 1 of 1) ...
```

Options 4 to 13 end with `API CALLS: n`, the number of requests that run sent (retries included). When one run
uses 1,000 calls or more (20% of Mist's default limit of 5,000 calls per hour), a note says so, so large
org-wide scans can be spaced out. Option 9 uses org-level requests only (about five, whatever the number of
sites), so it is safe to run at the start of every shift.

Site settings (`/setting`) are kept in memory for 5 minutes, so running options 1, 2, 3 or 8 again in the same
session does not re-read every site. Nothing is written to disk, and failed reads are never kept.

## Config drift baselines

Option 8 compares site variables against either a known-good **reference site** or a **baseline JSON file**.
See [`examples/mist_ssr_baseline_example.json`](examples/mist_ssr_baseline_example.json):

```json
{
  "required": {
    "SITE_CODE":   "^[A-Z]{3}[0-9]{2}$",
    "LAN_SUBNET":  "cidr",
    "LAN_GATEWAY": "ipv4",
    "NTP_SERVER":  ""
  }
}
```

Rules are `ipv4`, `cidr`, `integer`, a regular expression, or `""` for presence only.

## Testing

The test suite runs every menu option against a mocked Mist API. No network access or Mist account is needed.

```bash
python3 tests/test_toolkit.py template_ops_mist_ssr_tshoot_v3.0.py
```

On Python 3.6, install `requests` 2.27.x (`pip install -r requirements.txt` picks it automatically).

The suite checks report content, masking of secrets, search pagination, export safety, and that only HTTP `GET`
is ever used. Passing a previous release as a second argument also confirms that options 1 to 3 produce
byte-identical output to that release.

GitHub Actions runs the suite on Python 3.6, 3.9, 3.11 and 3.13 for every push and pull request. The 3.13 job
also runs `pyflakes` and posts a coverage report for the toolkit script on the run's summary page.

The examples in `docs/sample-output` and in this README are checked against real output on every run. After an
intended change to a report, regenerate them with:

```bash
UPDATE_SAMPLES=1 python3 tests/test_toolkit.py template_ops_mist_ssr_tshoot_v3.0.py
```

## Repository layout

```text
.
├── template_ops_mist_ssr_tshoot_v3.0.py   The toolkit (single file, fully documented)
├── requirements.txt
├── docs/
│   ├── Mist_SSR_Toolkit_Runbook_v3.0.pdf  Operator runbook for the NOC
│   └── sample-output/                     Example report for each option
├── examples/
│   └── mist_ssr_baseline_example.json     Baseline file for Option 8
├── tests/                                 Mocked-API regression tests
├── .github/                               CI workflow and issue templates
├── CHANGELOG.md
├── CONTRIBUTING.md                        Rules and steps for contributors
├── ROADMAP.md                             Planned work
├── SECURITY.md
└── LICENSE
```

## Author

**Travis Bonfigli**. See [CHANGELOG.md](CHANGELOG.md) for release history.

## Disclaimer

This is an independent project. It is not affiliated with, endorsed by, or supported by Juniper Networks or
Hewlett Packard Enterprise. Juniper, Mist and Session Smart are trademarks of their respective owners.
