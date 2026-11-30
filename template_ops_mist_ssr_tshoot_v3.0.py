#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==========================================================================
 JUNIPER MIST SSR - NOC TROUBLESHOOTING TOOLKIT
==========================================================================
 File           : template_ops_mist_ssr_tshoot_v3.0.py
 Version        : 3.0.3
 Author         : Travis Bonfigli
 Last Updated   : 2026-11-29
 Audience       : Tier 1 NOC / Network Operations
 Platform       : Juniper Mist cloud - Session Smart Router (SSR) WAN Edge
 Requirements   : Python 3.6 or later (tested on 3.6 through 3.13);
                  third-party package "requests"
 Operating Mode : STRICTLY READ-ONLY (HTTPS GET requests only)
==========================================================================

PURPOSE
    A read-only command-line reference and troubleshooting tool for network
    operators who support Juniper Session Smart Routers (SSR) managed by
    Juniper Mist.

    The tool answers the questions a Tier 1 engineer asks first on a call,
    without logging in to the Mist portal or touching a router:
        - Which site uses this site variable / this IP address?
        - What site variables are configured at this site?
        - Which WAN network owns this subnet, and which sites use it?
        - Is the SSR at this site healthy? Are its WAN ports up?
        - Where is the device with this serial / MAC / hostname?
        - What alarms and events has this site or SSR raised recently?
        - Are the SSR's WAN peer paths up, down, or degraded?
        - Does this site's variable set match our standard?
    Any report can then be exported to CSV or JSON for a ticket.

READ-ONLY GUARANTEE
    Every network call in this program passes through one method,
    MistClient.get() (Section C), which calls requests.Session.get() and
    nothing else. MistClient.paginated() and MistClient.search() are loops
    around get(). There is no code path that creates, updates or deletes
    anything in Mist. If you extend the tool, keep it that way.

    The only file the tool ever writes is an export the operator explicitly
    requests with menu option [E], on the operator's own computer.

ENVIRONMENT VARIABLES
    The tool reads its connection details from three environment variables.
    Set them in the shell before launching the program.

    +----------------+----------+-----------------------------------------+
    | Variable       | Required | Description                             |
    +----------------+----------+-----------------------------------------+
    | MIST_HOST      | Optional | Base URL of your Mist API cloud.        |
    |                |          | Default: https://api.mist.com           |
    |                |          | Must be an HTTPS origin with no path,   |
    |                |          | e.g. https://api.eu.mist.com            |
    | MIST_ORG_ID    | Yes *    | Mist Organization ID (UUID). Found in   |
    |                |          | Mist under Organization > Settings.     |
    | MIST_API_TOKEN | Yes *    | Mist API token used for authentication. |
    |                |          | A read-only (Observer) token is         |
    |                |          | strongly recommended.                   |
    +----------------+----------+-----------------------------------------+
    * If MIST_ORG_ID or MIST_API_TOKEN is not set, the program prompts for
      it at start-up. The token prompt is hidden (nothing is echoed).
      MIST_HOST is never prompted for; when unset the default is used.

    Example - Linux / macOS (bash, zsh):
        export MIST_HOST="https://api.mist.com"
        export MIST_ORG_ID="00000000-0000-0000-0000-000000000000"
        export MIST_API_TOKEN="<your read-only token>"

    Example - Windows PowerShell:
        $env:MIST_HOST      = "https://api.mist.com"
        $env:MIST_ORG_ID    = "00000000-0000-0000-0000-000000000000"
        $env:MIST_API_TOKEN = "<your read-only token>"

    Standard proxy variables (HTTPS_PROXY, NO_PROXY) and REQUESTS_CA_BUNDLE
    are also honored, for networks that require an outbound proxy.

QUICK START
    1. Install Python 3.6+ and requests: python3 -m pip install requests
    2. Set MIST_ORG_ID and MIST_API_TOKEN (and MIST_HOST if your org is not
       on the default Global 01 cloud), or enter them when prompted.
    3. Run: python3 template_ops_mist_ssr_tshoot_v3.0.py
    4. Choose a menu option. After each operation, press Enter to return.
       Choose Q (or press Ctrl+C) to exit.

MENU OPTIONS
    SITE VARIABLES AND NETWORKS
    [1] SITE VARIABLE LOOKUP / REVERSE IPv4 LOOKUP
        Enter a Mist site variable name (e.g. LOCAL_WEB_SERVER or
        {{LOCAL_WEB_SERVER}}) to find its value at every site. Alternatively,
        enter one complete IPv4 address to find site variables whose values
        contain that exact address. Results include site name, site ID, SSR
        hostname, and SSR serial number when inventory provides them.
        Sensitive variable names are masked/excluded from reverse searches.

    [2] LIST ALL SITE VARIABLES BY SITE
        Display all sites in alphabetical order with a connection indicator
        based on gateway live statistics. Choose a site number, 0 for all
        sites, A for connected sites, or Q to cancel. Each selected site
        receives a detailed variable report; sensitive values are masked.

    [3] WAN NETWORK LOOKUP BY IPv4 SUBNET
        Enter a canonical CIDR subnet (e.g. 192.168.1.0/24). Search the
        organization's WAN network definitions for matching subnet objects.
        Display name, subnet, VLAN ID, network ID, WAN Network Users (the
        API "tenants" field) and site references identifiable from direct
        site IDs, linked gateway templates, or site SSR configuration.
        WARNING: Organization networks can be reusable. This option does
        NOT prove all site usage and does NOT resolve variable-based subnets.

    SSR HEALTH AND STATUS
    [4] SSR HEALTH SNAPSHOT BY SITE
        Pick a site (number, part of its name, or L to list). For each SSR:
        status, model, serial, MAC, firmware, uptime, last seen, management
        IP, CPU/memory, every WAN port with its state and address, and a
        one-line HEALTH verdict (OK / ATTENTION / CRITICAL).

    [5] DEVICE LOOKUP (SERIAL / MAC / HOSTNAME)
        Enter any identifier. MAC addresses are accepted in any common
        format. Shows the SSR's site, gateway template, status, firmware,
        uptime and last seen, including devices not assigned to a site.

    [6] ALARMS AND RECENT EVENTS
        Pick a site, optionally one SSR, and a window (default 24 hours,
        maximum 7 days). Lists unacknowledged alarms by severity, and the
        most recent gateway events, newest first.

    [7] WAN PEER PATH STATUS
        Pick a site to list every SSR peer path with state, latency, loss,
        jitter and MOS, or ALL for an organization-wide list of paths that
        are DOWN or DEGRADED (thresholds in Section B).

    [9] ORG-WIDE HEALTH SWEEP
        Every site on one screen, worst first: SSRs connected, WAN ports
        down, peer paths down/degraded, unacknowledged critical alarms in
        the last 24 hours, and a site verdict. CRITICAL = an SSR is not
        connected; ATTENTION = a WAN port is not up, a peer path is down
        or degraded, or a critical alarm is open. Choose all sites or
        problem sites only. Uses org-level requests only (five, plus
        extra pages for very large results), however many sites exist.

    [12] RECENT REBOOTS
        Connected SSRs up for less than a window (default 24 hours, up to
        7 days), most recent boot first, with BOOTED AT (last seen minus
        uptime), status and firmware. Assigned SSRs that are not
        reporting are listed separately with their last-seen time.

    [13] BGP NEIGHBOR STATUS
        Pick a site or ALL. Every BGP neighbor of the SSRs with remote AS,
        state, uptime, received/sent routes and VRF, grouped by site with
        problems first. ESTABLISHED is healthy; any other state is a
        problem; a missing state is UNKNOWN. Optional problems-only view.

    COMPLIANCE AND REPORTING
    [8] CONFIG DRIFT CHECK (SITE VARIABLES)
        Compare one site or ALL sites against a baseline: a known-good
        reference site, or a baseline JSON file (format in Section M).
        Flags MISSING, EMPTY and INVALID values (FAIL), placeholders and
        stray whitespace (WARN), and variables not in the baseline (INFO).

    [10] ORG AUDIT LOG (RECENT CHANGES)
        Who changed what, and when: the Mist audit log for a window
        (default 24 hours, maximum 7 days), for all sites or one site,
        with an optional text filter. Newest first. Only each entry's
        message is shown; before/after configuration is never printed.

    [11] FIRMWARE COMPLIANCE
        Every SSR's firmware against a target: an exact version (Enter =
        the most common one in the org) or a minimum such as >=6.3.0.
        Shows versions in use with their share, then the SSRs that are
        OLDER, NEWER or UNKNOWN (or every SSR on request).

    [E] EXPORT LAST RESULT (CSV / JSON)
        Save the most recent report to a CSV or JSON file in the current
        directory for a ticket. Existing files are never overwritten;
        sensitive values stay masked; the API token is never written.

HOW THE DATA FLOWS
    main() -> MistClient -> one selected operation -> record_result()

    Option 1 -> list organization sites -> merge gateway inventory and
                live device statistics -> GET each site's settings ->
                compare variable names or IPv4 values -> print results.
    Option 2 -> list organization sites -> merge gateway inventory and
                live device statistics -> print alphabetical site menu ->
                GET selected sites' settings -> print variable reports.
    Option 3 -> list organization WAN networks -> compare exact IPv4 CIDR
                networks -> (only if a match exists) list sites, gateway
                templates and SSR inventory -> GET each site's settings and
                each SSR's device configuration -> inspect explicit
                site/template/device references -> print results.
    Option 4 -> sites + SSR inventory -> pick site -> GET the site's live
                gateway statistics -> print per-SSR health.
    Option 5 -> merged gateway inventory/stats + sites + templates ->
                match serial / MAC / name -> print location and status.
    Option 6 -> sites + SSR inventory -> pick site/SSR/window -> search
                site alarms and gateway events -> print both.
    Option 7 -> sites + SSR inventory -> pick site or ALL -> search org
                peer path statistics -> classify and print.
    Option 9 -> sites + SSR inventory -> one org peer path search and one
                org alarm search -> count per site -> print worst first.
    Option 8 -> baseline (reference site settings or JSON file) -> GET each
                target site's settings -> check -> print summary + detail.
    Option 12-> window + sites + merged gateway inventory/stats -> compare
                uptime with the window -> print reboots and silent SSRs.
    Option 13-> sites + SSR inventory -> pick site or ALL -> search org
                BGP peer statistics -> classify and print by site.
    Option 10-> window + sites + SSR inventory -> pick site or all ->
                page through the org audit log -> filter -> print.
    Option 11-> sites + merged gateway inventory/stats -> target version
                -> compare version numbers -> print summary and SSRs.
    Export   -> write the stored rows of the last report to CSV or JSON.

MIST ENDPOINTS USED (ALL READ-ONLY HTTP GET)
    Endpoint                                               Used by option
    -----------------------------------------------------  --------------
    GET /api/v1/orgs/{org_id}/sites                         1-13
    GET /api/v1/orgs/{org_id}/inventory?type=gateway        1-13
    GET /api/v1/orgs/{org_id}/stats/devices?type=gateway    1-13
        &fields=*
    GET /api/v1/sites/{site_id}/setting                     1, 2, 3, 8
    GET /api/v1/orgs/{org_id}/networks                      3
    GET /api/v1/orgs/{org_id}/gatewaytemplates              3, 5
    GET /api/v1/sites/{site_id}/devices/{device_id}         3
    GET /api/v1/sites/{site_id}/stats/devices?type=gateway  4
    GET /api/v1/sites/{site_id}/alarms/search               6
    GET /api/v1/sites/{site_id}/devices/events/search       6
    GET /api/v1/orgs/{org_id}/stats/vpn_peers/search        7, 9
    GET /api/v1/orgs/{org_id}/alarms/search                 9
    GET /api/v1/orgs/{org_id}/stats/bgp_peers/search        13
    GET /api/v1/orgs/{org_id}/logs                          10

    List endpoints are paginated with page/limit query parameters; search
    endpoints are followed through their "next" links (Section C).

STATUS VALUES
    Site status (Options 1, 2 and the site pickers):
        CONNECTED     At least one SSR at the site reports connected/online.
        DISCONNECTED  Every SSR at the site explicitly reports disconnected.
        UNKNOWN       SSRs exist, but Mist did not report a definitive state.
        NO SSR        No gateway is assigned to the site in Mist inventory.
    SSR health (Option 4):   OK / ATTENTION / CRITICAL
    Site health (Option 9):  CRITICAL / ATTENTION / OK / NO SSR
    Peer path (Option 7):    UP / DEGRADED / DOWN
    Drift result (Option 8): PASS / WARN / FAIL
    Firmware (Option 11):    COMPLIANT / OLDER / NEWER / UNKNOWN
    Reboots (Option 12):     REBOOTED / NOT REPORTING / UPTIME UNKNOWN
    BGP neighbor (Opt. 13):  ESTABLISHED, or IDLE / CONNECT / ACTIVE /
                             OPEN_SENT / OPEN_CONFIG / UNKNOWN (problems)

SECURITY AND ACCURACY NOTES
    - HTTPS certificate verification remains enabled; redirects disabled.
    - Requests are retried for transient 429/5xx responses.
    - Search pagination links are followed only on the configured host.
    - API token is hidden when entered interactively and is never printed
      or exported; environment variables are also supported. Do not share
      tokens or unredacted API responses.
    - Sensitive variable detection uses keywords, not a comprehensive DLP
      policy. Review reports and exports before sharing; they can contain
      internal IP addresses.
    - CSV exports neutralize spreadsheet formulas (cells starting with
      = + - @, a tab or a carriage return).
    - Connection state is derived from Mist status fields; UNKNOWN means
      insufficient information, not necessarily a disconnected router.
    - Reports reflect data returned by the Mist API at query time.

SOURCE LAYOUT (matches the SECTION banners in this file)
    A. Standard library and third-party imports
    B. Configuration constants, display/format helpers, result capture
    C. Mist API client: authentication, GET, pagination, search
    D. Option 1: site variable search and reverse IPv4 lookup
    E. SSR inventory, live status, site tables and site picker (shared)
    F. Option 2: site variable reports
    G. Terminal progress display (single updating line)
    H. Network helpers and Option 3: WAN network lookup by subnet
    I. Option 4: SSR health snapshot by site
    J. Option 5: device lookup by serial, MAC or hostname
    K. Option 6: alarms and recent events
    L. Option 7: WAN peer path status
    L2. Option 9: org-wide health sweep
    L3. Option 12: recent reboots
    L4. Option 13: BGP neighbor status
    M. Option 8: config drift check
    M2. Option 10: org audit log (recent changes)
    M3. Option 11: firmware compliance
    N. Export last result to CSV or JSON
    O. Main menu and program entry point

MAINTENANCE GUIDANCE
    Keep network operations in MistClient.get(), paginated() and search().
    Use GET only. Add new troubleshooting options as separate functions and
    register them with one line in MENU (Section O). Call record_result()
    at the end of a report so it can be exported. Preserve alphabetical
    ordering and UNKNOWN status rather than inventing missing facts. Test
    any changes with mocked API responses before using the tool against a
    production Mist organization. Record every change in the CHANGELOG
    below and update VERSION in Section B.

CHANGELOG
    Unreleased
         - NEW [9] Org-wide health sweep: every site on one screen, worst
           first, with SSRs connected, WAN ports down, peer paths down or
           degraded, critical alarms (last 24h) and a site verdict:
           CRITICAL when an SSR is not connected, ATTENTION when a WAN
           port is not up, a peer path is down or degraded, or a critical
           alarm is open. Export rows carry the reason. All sites or
           problem sites only. Org-level API calls only (five, plus pages
           for large orgs), never one per site.
         - NEW [10] Org audit log: who changed what and when, for a window
           of up to 7 days, all sites or one, with a text filter. Shows
           only the message; before/after configuration is never shown.
         - pick_site() gains blank_all (Enter = all sites) for Option 10.
         - NEW [11] Firmware compliance: SSR firmware across the org
           against an exact target (default: the most common version) or
           a minimum (>=6.3.0), compared as version numbers. SSRs with no
           reported version are UNKNOWN, never compliant.
         - NEW [12] Recent reboots: connected SSRs up for less than a
           window (default 24h), newest boot first, plus assigned SSRs not
           reporting. Missing uptime is UNKNOWN, never a reboot.
         - NEW [13] BGP neighbor status for a site or all sites: remote
           AS, state, uptime, routes and VRF, problems first. Anything not
           ESTABLISHED is a problem; a missing state is UNKNOWN.

    3.0.3  2026-11-29  Travis Bonfigli
         - HTTP 429 (rate limit): the retry now waits the time Mist asks for
           in Retry-After (1 to 30 seconds) instead of the fixed 1/2/4 s
           backoff.
         - Every retry prints one line saying why and for how long, e.g.
           "Mist rate limit hit, waiting 4s (retry 1 of 3) ...", "Mist
           server error 503, waiting 2s (retry 1 of 3) ..." or "Connection
           to Mist lost (Timeout), retrying in 2s (retry 1 of 1) ...".
         - A dropped connection or timeout is retried once after 2 seconds.
           TLS certificate and proxy errors still fail at once.
         - Options 4 to 8 end with "API CALLS: n" (requests sent, retries
           included) and a note when one run uses 20% or more of Mist's
           5,000 calls per hour. Options 1 to 3 are unchanged.
         - Site settings are kept in memory for 5 minutes, so options 1, 2,
           3 and 8 run again quickly within a session. Output is unchanged.
         - Source re-wrapped so no line is over 100 characters; the code
           itself is unchanged (identical syntax tree).
         - Operator runbook (docs/) rebuilt for 3.0.3.

    3.0.2  2026-11-29  Travis Bonfigli
         - CSV export: cells starting with a tab or a carriage return are
           now neutralized too, alongside = + - @.
         - CI: test matrix pinned to Ubuntu 24.04 so the Python 3.9 job
           runs again.

    3.0.1  2026-11-29  Travis Bonfigli
         Hardening release. No change to reports for normal Mist data.
         - Every option now copes with unexpected API data (a site settings
           response that is not an object, list fields returned as other
           types, non-numeric timestamps). A bad site is reported and the
           scan continues instead of stopping.
         - Main menu safety net: any unexpected error prints a one-line
           message and returns to the menu; it never ends the session with
           a traceback.
         - Python 3.6: verified on CPython 3.6.15 with requests 2.27.1 (the
           last requests release for 3.6). Added a start-up version check,
           and safe_console() so non-ASCII site or device names print as
           '?' instead of crashing under a C/POSIX locale.
         - New helpers: site_settings(), as_list(), as_number(),
           safe_console().
         - Robustness tests: HTTP errors on every endpoint and randomized
           malformed payloads for every option.

    3.0  2026-11-29  Travis Bonfigli
         Feature release. Options 1 to 3 are unchanged in behavior and
         output, except that Option 1's invalid-address hint now uses a
         generic example IP (10.1.2.3).
         - NEW [4] SSR health snapshot by site: status, firmware, uptime,
           last seen, CPU/memory, WAN port state, health verdict.
         - NEW [5] Device lookup by serial, MAC (any format) or hostname.
         - NEW [6] Alarms and recent events for a site or one SSR, with a
           selectable time window.
         - NEW [7] WAN peer path status for a site, or org-wide down and
           degraded paths.
         - NEW [8] Config drift check against a reference site or a
           baseline JSON file.
         - NEW [E] Export the last report to CSV or JSON.
         - Main menu grouped by task; defined once in MENU.
         - MistClient.search() added for Mist search endpoints.
         - Gateway inventory merge split into merged_gateways() so Option 5
           can include devices that are not assigned to a site.
         - Full header documentation, environment variable reference,
           endpoint table, section summaries and inline comments.
         - Endpoint list now includes GET /sites/{id}/devices/{id}, which
           Option 3 already used. SOURCE LAYOUT matches section banners.

    2.0  Travis Bonfigli
         Presentation update.
         - Option 3 prints associated SITE ID and EVIDENCE on separate
           lines. This avoids long combined lines in narrow NOC terminal
           windows. Network lookup, site matching, tenant/user extraction,
           and all other operational behavior remain unchanged.

    1.9  Travis Bonfigli
         Correction.
         - Option 3 now reads the Mist organization WAN Network API's
           `tenants` dictionary, which is displayed as "Users" in the Mist
           GUI. Earlier releases looked for `user` / `users`, so they could
           falsely report no users. Tenant addresses are also shown when
           present. The established site-association logic, read-only
           HTTP GET behavior, and scanning display remain unchanged.

    1.0 - 1.8  Travis Bonfigli
         Earlier releases (not itemized in this changelog).
==========================================================================
"""

# ============================================================================
# SECTION A | STANDARD LIBRARY AND THIRD-PARTY IMPORTS
# ============================================================================
# Everything except "requests" ships with Python: csv/json support the
# export option and re supports MAC and baseline matching. If requests is
# missing, the program exits with a one-line install hint, not a traceback.
# ----------------------------------------------------------------------------
import os
import sys
import time
import copy
import csv
import email.utils
import getpass
import io
import ipaddress
import json
import re
import textwrap
from urllib.parse import urlparse

# The toolkit targets Python 3.6 and later (no f-strings, no 3.7+ APIs).
if sys.version_info < (3, 6):
    sys.exit('Python 3.6 or later is required (found {}.{}).'.format(*sys.version_info[:2]))

try:
    import requests
except ImportError:
    sys.exit('Install dependency: python3 -m pip install requests')


# ============================================================================
# SECTION B | CONFIGURATION CONSTANTS, DISPLAY HELPERS, RESULT CAPTURE
# ============================================================================
# VERSION  : Shown in the start-up banner and the main menu. Update it
#            together with the CHANGELOG in the header.
# SENSITIVE: Upper-case keywords. Any site variable whose NAME contains one
#            of them is masked on screen and skipped by reverse-IP search.
#            Add a keyword here to protect another class of variable.
# Also here: report width and thresholds for Options 4-13, timestamp and
# table formatting helpers, and record_result() which stores the last
# report for export.
# ----------------------------------------------------------------------------
VERSION = '3.0.3'
SENSITIVE = ('PASSWORD', 'PASSWD', 'SECRET', 'TOKEN', 'PRIVATE', 'API_KEY', 'CREDENTIAL',
             'AUTH_KEY', 'PSK')


def sensitive(name):
    """Return True when a variable name resembles a credential or secret.

    The keyword list is intentionally conservative and case-insensitive.
    It is used to mask displayed values and skip reverse-IP indexing of
    secret-like variables. It cannot detect every sensitive field."""
    upper = str(name).upper()
    return any(word in upper for word in SENSITIVE)


def display(value):
    """Convert an arbitrary Mist API value into human-readable text.

    Null becomes '(null)'; dictionaries/lists are JSON-serialized with
    sorted keys; scalar values become strings. This is for display only."""
    if value is None:
        return '(null)'
    if isinstance(value, (dict, list)):
        import json
        return json.dumps(value, sort_keys=True)
    return str(value)

# ---------------------------------------------------------------------------
# Report layout and threshold settings (Options 4 to 13)
# ---------------------------------------------------------------------------
WIDTH = 100                      # Width of every report rule and table.
EVENT_WINDOW_DEFAULT_HOURS = 24  # Option 6 default look-back window.
EVENT_WINDOW_MAX_HOURS = 168     # Option 6 maximum look-back (7 days).
EVENTS_SHOWN = 50                # Option 6 prints at most this many events.
PEER_LATENCY_MS = 150            # Option 7: flag an UP path above this...
PEER_LOSS_PCT = 2.0              # ...or above this packet loss...
PEER_JITTER_MS = 30              # ...or above this jitter, as DEGRADED.

# Option 8 treats these site variable values as unfinished placeholders.
PLACEHOLDER_VALUES = ('TBD', 'TODO', 'CHANGEME', 'CHANGE_ME', 'PLACEHOLDER',
                      'XXX', 'X.X.X.X', 'N/A', 'NULL')

# The most recent report, kept in memory so menu option [E] can export it.
# Each option stores a list of flat rows (column -> value) that are already
# masked where sensitive. Nothing is written to disk unless [E] is chosen.
LAST_RESULT = {'option': '', 'title': '', 'rows': [], 'captured': None}


def record_result(option, title, rows):
    """Store the rows of the report just printed for a later export.

    option -- short label such as 'OPTION 4'
    title  -- human-readable report title, used in the export file
    rows   -- list of dictionaries; every value must already be safe to share
    """
    LAST_RESULT['option'] = option
    LAST_RESULT['title'] = title
    LAST_RESULT['rows'] = [dict(row) for row in rows]
    LAST_RESULT['captured'] = time.time()


def mask(name, value):
    """Return a display string for a site variable, masking secret names."""
    return '[MASKED - SENSITIVE]' if sensitive(name) else display(value)


def title_block(title, subtitle=None):
    """Print a report heading framed by full-width '=' rules."""
    print('\n' + '=' * WIDTH)
    print(' ' + title)
    if subtitle:
        print(' ' + subtitle)
    print('=' * WIDTH)


def print_table(columns, rows, indent=1, wrap=False):
    """Print a fixed-width text table.

    columns -- list of (heading, width); the last width may be None, in
               which case that column uses the rest of the report width.
    rows    -- list of sequences, one value per column.
    wrap    -- when True, a long value in the LAST column continues on the
               next line(s) instead of being shortened.
    Other long values are shortened with '...' by clip() so columns stay
    aligned."""
    used = indent + sum((w or 0) + 2 for _, w in columns[:-1])
    widths = [w for _, w in columns[:-1]] + [columns[-1][1] or max(6, WIDTH - used)]

    def line(values):
        """Return one formatted, aligned table row."""
        cells = [clip('-' if v is None or v == '' else v, w).ljust(w)
                 for v, w in zip(values, widths)]
        return (' ' * indent + '  '.join(cells)).rstrip()
    print(line([h for h, _ in columns]))
    print(' ' * indent + '-' * (sum(widths) + 2 * (len(widths) - 1)))
    for row in rows:
        row = list(row)
        last = ' '.join(str(row[-1]).split()) if row[-1] not in (None, '') else ''
        if not wrap or len(last) <= widths[-1]:
            print(line(row))
            continue
        # Continuation lines leave the other columns blank.
        parts = textwrap.wrap(last, widths[-1], break_on_hyphens=False) or ['']
        print(line(row[:-1] + [parts[0]]))
        for part in parts[1:]:
            print(line([' '] * (len(row) - 1) + [part]))


def fmt_duration(seconds):
    """Format a number of seconds as '12d 04h 31m', '3h 05m' or '7m'."""
    try:
        seconds = int(float(seconds))
    except (TypeError, ValueError):
        return '-'
    if seconds < 0:
        return '-'
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return '{}d {:02d}h {:02d}m'.format(days, hours, minutes)
    if hours:
        return '{}h {:02d}m'.format(hours, minutes)
    return '{}m'.format(minutes) if minutes else '{}s'.format(seconds)


def fmt_time(epoch, with_age=False):
    """Format a Mist epoch timestamp as local 'YYYY-MM-DD HH:MM:SS'.

    Mist uses seconds for most fields and milliseconds for a few; values
    that are too large to be seconds are converted. With with_age=True the
    elapsed time is appended, e.g. '2026-11-29 08:12:44 (34s ago)'."""
    try:
        epoch = float(epoch)
    except (TypeError, ValueError):
        return '-'
    if epoch <= 0:
        return '-'
    if epoch > 1e11:
        epoch /= 1000.0
    text = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(epoch))
    age = time.time() - epoch
    if with_age and age >= 0:
        text += ' ({} ago)'.format(fmt_duration(age))
    return text


def fmt_number(value, suffix='', digits=1):
    """Format a numeric metric such as latency, or '-' when not reported."""
    try:
        return '{:.{}f}{}'.format(float(value), digits, suffix)
    except (TypeError, ValueError):
        return '-'


def as_list(value):
    """Return value as a list: lists unchanged, a string as [string], else [].

    Mist list fields (macs, hostnames, ips) are normally lists; this keeps a
    missing or unexpected value from breaking a report."""
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value] if isinstance(value, str) and value else []


def as_number(value):
    """Return value as a float for sorting, or 0.0 when it is not numeric."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def safe_console():
    """Stop non-ASCII text (e.g. a site named "Zurich-Buro" with accents)
    from crashing the program on Python 3.6.

    Python 3.6 running under a C/POSIX locale (common over SSH and on minimal
    Linux jump hosts) writes to the terminal as ASCII, and printing any other
    character raises UnicodeEncodeError. Python 3.7+ corrects this itself.
    Here stdout keeps its encoding, but characters it cannot show are printed
    as '?' instead of stopping the report. Nothing changes on a UTF-8
    terminal."""
    stream = sys.stdout
    encoding = (getattr(stream, 'encoding', None) or '').lower().replace('-', '').replace('_', '')
    if encoding in ('utf8', 'utf16', 'utf32') or not hasattr(stream, 'buffer'):
        return
    try:
        sys.stdout = io.TextIOWrapper(stream.buffer, encoding=stream.encoding,
                                      errors='replace', line_buffering=True)
    except (AttributeError, ValueError, LookupError):
        pass


def local_zone():
    """Return the local time zone label printed under time-based reports."""
    return time.strftime('%Z') or 'local time'



# ============================================================================
# SECTION C | MIST API CLIENT: AUTHENTICATION, GET, PAGINATION, SEARCH
# ============================================================================
# This class is the ONLY code in the program that talks to the network.
#   get()       -> one HTTPS GET with timeout, TLS verification and retry.
#   paginated() -> repeats get() over page=1..N and returns one merged list.
#   search()    -> follows the 'next' links of Mist .../search endpoints.
# No other HTTP verb is used anywhere, which is what keeps the tool
# read-only. Keep all future API access inside these three methods.
# ----------------------------------------------------------------------------
# True while progress() has a single-line counter drawn on a terminal.
PROGRESS_ACTIVE = False


def retry_notice(message):
    """Tell the operator about a retry, on its own line.

    If the one-line site counter from progress() is on screen, it is
    cleared first so the notice never overprints it; the counter is drawn
    again on the next progress() update."""
    global PROGRESS_ACTIVE
    if PROGRESS_ACTIVE and sys.stdout.isatty():
        sys.stdout.write('\r' + (' ' * 38) + '\r')
    PROGRESS_ACTIVE = False
    print(' ' + message)


def retry_wait(response, default):
    """Return the seconds to wait after an HTTP 429 from Mist.

    Mist sends a Retry-After header with a rate-limit response: a whole
    number of seconds, or (rarely) an HTTP date. That wait is used, kept
    between 1 and 30 seconds so one menu option never stalls for long.
    A missing or unreadable header falls back to the normal backoff."""
    headers = getattr(response, 'headers', None) or {}
    value = str(headers.get('Retry-After') or '').strip()
    if value.isdigit():
        seconds = int(value)
    else:
        parsed = email.utils.parsedate_tz(value) if value else None
        if parsed is None:
            return default
        seconds = int(email.utils.mktime_tz(parsed) - time.time() + 0.999)
    return max(1, min(seconds, 30))


class MistClient(object):
    """Authenticated, read-only client for the Juniper Mist REST API.

    Attributes:
        host    -- validated HTTPS origin, e.g. https://api.mist.com
        org     -- Mist organization ID used to build /orgs/{org} paths
        session -- requests.Session carrying the Authorization header

    One instance is created by main() and shared by every menu option so
    the TCP/TLS connection and headers are reused between requests."""

    def __init__(self, host, org, token):
        """Create an authenticated, reusable Mist REST session.

        Validate that the supplied host is an HTTPS origin with no URL path.
        Store the organization ID and token in session headers; do not print
        the token. Requests retains TLS verification in get()."""
        # Reject http://, a missing hostname, or a URL with a path such as
        # https://api.mist.com/api/v1 (paths are added per request below).
        parsed = urlparse(host)
        if parsed.scheme != 'https' or not parsed.netloc or parsed.path not in ('', '/'):
            raise ValueError('MIST_HOST must be an HTTPS origin, e.g. https://api.mist.com')
        self.host = host.rstrip('/')
        self.org = org
        # HTTP requests sent so far, retries included (shown after options 4-13).
        self.calls = 0
        # Mist expects 'Authorization: Token <api_token>'. The token lives only
        # in the session headers and is never printed or logged.
        self.session = requests.Session()
        self.session.headers.update({'Authorization': 'Token ' + token,
                                     'Accept': 'application/json'})
        # Honor HTTPS_PROXY / NO_PROXY / REQUESTS_CA_BUNDLE from the environment.
        self.session.trust_env = True

    def get(self, path, params=None):
        """Send one authenticated, read-only HTTPS GET to Mist.

        The request has a 30-second timeout, verifies TLS certificates and
        refuses redirects. Retry up to three times after the first attempt
        for HTTP 429 and selected transient 5xx responses, with backoff. On
        429 the wait Mist asks for (Retry-After) is used; see retry_wait().
        A dropped connection or a timeout is retried once after 2 seconds;
        a TLS certificate or proxy failure is never retried.
        Raise a RuntimeError for unsuccessful HTTP responses; return JSON
        for successful responses. Never perform write operations here."""
        # Up to 4 attempts in total: the first request plus 3 retries.
        url = self.host + path
        network_retried = False
        for attempt in range(4):
            self.calls += 1
            try:
                response = self.session.get(url, params=params, timeout=30, verify=True,
                                            allow_redirects=False)
            except (requests.exceptions.SSLError, requests.exceptions.ProxyError):
                # Certificate or proxy problems are not transient: fail now.
                raise
            except (requests.ConnectionError, requests.Timeout) as exc:
                # A dropped connection or timeout is retried once (GET is safe
                # to repeat). A second failure ends with a one-line error.
                if network_retried or attempt >= 3:
                    raise RuntimeError('Mist GET {} failed: could not reach Mist ({})'.format(
                        path, type(exc).__name__))
                network_retried = True
                kind = 'Timeout' if isinstance(exc, requests.Timeout) else 'ConnectionError'
                retry_notice('Connection to Mist lost ({}), retrying in 2s '
                             '(retry 1 of 1) ...'.format(kind))
                time.sleep(2)
                continue
            # 429 = Mist rate limit; 5xx = transient cloud error. Back off for
            # 1, 2 then 4 seconds (or, on 429, the Retry-After wait) and retry.
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                wait = min(2 ** attempt, 8)
                if response.status_code == 429:
                    wait = retry_wait(response, wait)
                    reason = 'Mist rate limit hit'
                else:
                    reason = 'Mist server error {}'.format(response.status_code)
                retry_notice('{}, waiting {}s (retry {} of 3) ...'.format(
                    reason, wait, attempt + 1))
                time.sleep(wait)
                continue
            # Any other non-2xx status stops here. Common causes for operators:
            #   401 = token invalid or expired, 403 = token lacks privilege for
            #   this org, 404 = wrong org/site ID or wrong MIST_HOST region.
            if not 200 <= response.status_code < 300:
                raise RuntimeError('Mist GET {} returned HTTP {}'.format(
                    path, response.status_code))
            return response.json()

    def paginated(self, path, params=None):
        """Retrieve all pages of a Mist list endpoint.

        Mist typically paginates large site and device inventories. This
        method requests 100 entries per page and merges them into one list.
        Stop on an empty page, the advertised total, or a short final page.
        Enforce a 1,000-page safety limit to avoid an infinite loop."""
        # Mist list endpoints return either a bare JSON list or an object of
        # the form {'results': [...], 'total': N}. Both shapes are handled.
        items = []
        page = 1
        while True:
            query = dict(params or {})
            query.update({'page': page, 'limit': 100})
            payload = self.get(path, query)
            if isinstance(payload, list):
                batch = payload
                total = None
            elif isinstance(payload, dict):
                batch = payload.get('results', [])
                total = payload.get('total')
            else:
                raise RuntimeError('Unexpected API response while listing sites/devices')
            if not isinstance(batch, list):
                raise RuntimeError('Unexpected paginated response structure')
            items.extend(batch)
            # Stop when a page is empty, when the advertised total is reached, or
            # (no total given) when a page comes back shorter than the page size.
            if (not batch or (total is not None and len(items) >= int(total))
                    or (total is None and len(batch) < 100)):
                break
            page += 1
            if page > 1000:
                raise RuntimeError('Pagination exceeded 1000 pages')
        return items

    def search(self, path, params=None, max_pages=20):
        """Retrieve all results of a Mist ".../search" endpoint.

        Search endpoints (alarms, events, peer paths) do not use page
        numbers. Each response carries a 'results' list and, when more data
        exists, a 'next' link to the following page. This method follows
        'next' with further GET requests until it is absent or max_pages is
        reached.

        Security: a 'next' link is only followed when it is a relative
        /api/v1/ path on the configured MIST_HOST, so the token is never
        sent to any other host.

        Returns (items, truncated) where truncated is True when the page
        limit stopped the retrieval before the last page."""
        items = []
        payload = self.get(path, params)
        pages = 1
        while True:
            if not isinstance(payload, dict):
                raise RuntimeError('Unexpected search response structure')
            batch = payload.get('results') or []
            if not isinstance(batch, list):
                raise RuntimeError('Unexpected search response structure')
            items.extend(batch)
            link = payload.get('next')
            if not batch or not link:
                return items, False
            if pages >= max_pages:
                return items, True
            link = str(link)
            # Accept an absolute link only when it points at our own host.
            if link.startswith(self.host + '/'):
                link = link[len(self.host):]
            if not link.startswith('/api/v1/'):
                raise RuntimeError('Refusing to follow an unexpected pagination link')
            payload = self.get(link)
            pages += 1



# ============================================================================
# SECTION D | OPTION 1: VARIABLE SEARCH AND REVERSE IP
# ============================================================================
# Menu option [1]. The operator enters either a site variable name or an
# IPv4 address; every site's settings are read and compared.
#   matching_ipv4()   -> exact-token IPv4 comparison helper.
#   variable_lookup() -> the interactive option itself.
# ----------------------------------------------------------------------------
def matching_ipv4(value, target):
    """Determine whether a value contains the exact target IPv4 address.

    Recursively inspect lists/dictionaries, and split strings on whitespace,
    commas, or semicolons. Require full-token equality, so an IP within a
    longer IP, URL, or CIDR is not incorrectly treated as a match."""
    if isinstance(value, dict):
        return any(matching_ipv4(v, target) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(matching_ipv4(v, target) for v in value)
    if not isinstance(value, str):
        return False
    # Support an IP as a scalar or in a comma/whitespace-separated value.
    # Deliberately do not match an IP embedded in a CIDR, URL or larger token.
    import re
    for token in re.split(r'[\s,;]+', value.strip()):
        if token == target:
            return True
    return False


def variable_lookup(client):
    """Option 1: search site variables by name or reverse-search by IPv4.

    1. Read the operator's input and identify the search mode.
    2. Load organization sites and merged SSR inventory.
    3. GET each site's settings and inspect its ``vars`` dictionary.
    4. Accumulate ALL matches, retaining site ID and matched variable.
    5. Show a compact in-place scan counter and a formatted final report.
    6. Include SSR hostnames/serials; mark unavailable inventory honestly.

    Name searches are exact and case-sensitive (with suggestions). IPv4
    searches use exact value tokens and exclude sensitive variable names.
    Individual site API failures are recorded so the scan can continue."""
    print('\n' + '=' * 100)
    print(' OPTION 1 | SITE VARIABLE SEARCH / REVERSE IPv4 LOOKUP')
    print('=' * 100)
    # --- Step 1: read and classify the operator's input ----------------
    raw = input('Enter variable name, {{VARIABLE_NAME}}, or IPv4 address: ').strip()
    if not raw:
        print('No search entered; returning to menu.')
        return

    # An IPv4 address selects reverse mode; otherwise treat input as a name.
    try:
        ip = ipaddress.ip_address(raw)
    except ValueError:
        ip = None

    if ip is not None:
        if not isinstance(ip, ipaddress.IPv4Address):
            print('Only four-octet IPv4 addresses are supported for reverse lookup.')
            return
        mode = 'IP'
        target = str(ip)
    else:
        # Reject IP-looking but invalid input instead of searching as a variable.
        if all(c in '0123456789.' for c in raw) and '.' in raw:
            print('Invalid IPv4 address. Enter four octets, for example 10.1.2.3.')
            return
        # Accept NAME or {{NAME}}; the braces are stripped before searching.
        mode = 'NAME'
        target = raw[2:-2].strip() if raw.startswith('{{') and raw.endswith('}}') else raw
        if not target:
            print('No variable name entered.')
            return

    # --- Step 2: load sites and SSR inventory --------------------------
    print('\n Search mode : {}'.format(
        'REVERSE IPv4 LOOKUP' if mode == 'IP' else 'VARIABLE NAME LOOKUP'))
    print(' Search term : {}'.format(target))
    print(' Loading organization sites and SSR inventory...')
    sites = client.paginated('/api/v1/orgs/{}/sites'.format(client.org))
    try:
        # Inventory is a nice-to-have here: if it fails, the variable search
        # still runs and results simply show no SSR details.
        by_site = load_ssr_inventory(client)
    except (RuntimeError, ValueError, requests.RequestException) as exc:
        print(' WARNING: SSR inventory unavailable ({}). '
              'Site variables will still be checked.'.format(exc))
        by_site = {}

    # Alphabetical by site name (ties broken by site ID) for stable output.
    ordered = sorted((s for s in sites if isinstance(s, dict) and s.get('id')),
                     key=lambda s: (str(s.get('name') or '').casefold(), str(s['id'])))
    # matches     -> (site_name, site_id, variable_name, value) tuples
    # suggestions -> names differing only by case, offered if no match
    # errors      -> per-site failures, reported after the scan
    matches = []
    suggestions = set()
    errors = []
    # --- Step 3: scan every site's variables ---------------------------
    # Each site is queried independently; one failure does not abort the scan.
    for index, site in enumerate(ordered, 1):
        sid = str(site['id'])
        site_name = str(site.get('name') or 'UNNAMED SITE')
        progress(index, len(ordered))
        try:
            settings = site_settings(client, sid)
            variables = settings.get('vars') or {}
            if not isinstance(variables, dict):
                raise ValueError('Unexpected site variables structure')
            # NAME mode: exact, case-sensitive key match.
            if mode == 'NAME':
                if target in variables:
                    matches.append((site_name, sid, target, variables[target]))
                else:
                    suggestions.update(str(k) for k in variables
                                       if str(k).lower() == target.lower())
            else:
                # IP mode: check every non-sensitive variable's value.
                for key, value in variables.items():
                    # Never expose or reverse-index credentials and secret values.
                    if sensitive(key):
                        continue
                    if matching_ipv4(value, target):
                        matches.append((site_name, sid, str(key), value))
        except (RuntimeError, ValueError, requests.RequestException) as exc:
            errors.append('{}: {}'.format(site_name, exc))
    finish_progress()

    # --- Step 4: print the report --------------------------------------
    print('=' * 100)
    print(' {} | {} | MATCHES: {} | SITES CHECKED: {}/{}'.format(
        'REVERSE IPv4 LOOKUP' if mode == 'IP' else 'VARIABLE NAME LOOKUP',
        target, len(matches), len(ordered) - len(errors), len(ordered)))
    print('=' * 100)
    for count, (site_name, sid, key, value) in enumerate(matches, 1):
        print(' [{:03d}] SITE: {}'.format(count, site_name.upper()))
        print('       SITE ID   : {}'.format(sid))
        print('       VARIABLE  : {}'.format(key))
        print('       VALUE     : {}'.format(
            '[MASKED - SENSITIVE]' if sensitive(key) else display(value)))
        # List every SSR at the matching site; extra routers print as SSR (CONT).
        routers = by_site.get(sid, [])
        if routers:
            for idx, router in enumerate(sorted(
                    routers, key=lambda d: str(d.get('name') or d.get('serial') or '').lower())):
                print('       {:<10}: {} | SERIAL: {}'.format(
                    'SSR' if idx == 0 else 'SSR (CONT)',
                    router.get('name') or router.get('hostname') or 'UNNAMED SSR',
                    router.get('serial') or 'SERIAL UNAVAILABLE'))
        else:
            print('       SSR       : NO SSR ASSOCIATED WITH SITE IN MIST INVENTORY')
        print('-' * 100)
    # --- Step 5: footer - no-match notice, suggestions, errors ---------
    if not matches:
        print(' No matching {} found.'.format(
            'site variable values for this IPv4 address' if mode == 'IP' else 'variable names'))
    if suggestions and mode == 'NAME':
        print(' Case-sensitive alternatives: {}'.format(', '.join(sorted(suggestions))))
    if errors:
        print('\n WARNING: {} site(s) could not be checked; '
              'results may be incomplete.'.format(len(errors)))
        for error in errors:
            print('   - {}'.format(error))
    if mode == 'IP':
        print(' Note: Exact IPv4 value matches only; '
              'CIDR subnets and secret variables are excluded.')
    # Keep the rows for menu option [E]; values are masked as displayed.
    record_result('OPTION 1', '{} - {}'.format(
        'Reverse IPv4 lookup' if mode == 'IP' else 'Variable lookup', target),
        [{'site': site_name, 'site_id': sid, 'variable': key, 'value': mask(key, value),
          'ssr': ', '.join(device_name(d) for d in by_site.get(sid, [])),
          'serial': ', '.join(str(d.get('serial') or '') for d in by_site.get(sid, []))}
         for site_name, sid, key, value in matches])
    print(' Read-only scan complete.\n')



# ============================================================================
# SECTION E | SSR INVENTORY, LIVE STATUS, SITE TABLES, AND SITE PICKER
# ============================================================================
# Shared helpers used by every option.
#   merged_gateways()    -> [SSR, ...] inventory + live stats, incl. unassigned.
#   load_ssr_inventory() -> {site_id: [SSR, ...]} grouped from merged_gateways().
#   site_status()        -> CONNECTED / DISCONNECTED / UNKNOWN / NO SSR.
#   clip()               -> trims text to fit a fixed-width table column.
#   print_site_menu()    -> the numbered site-selection table for Option 2.
#   load_sites()         -> organization sites in the standard sort order.
#   pick_site()          -> site chooser (number / name / L / ALL) for 4-13.
#   device_status(), device_name(), norm_mac() -> small device helpers.
# ----------------------------------------------------------------------------
def merged_gateways(client):
    """Merge gateway inventory and live device statistics by ID or MAC.

    Static inventory gives device assignments and identifiers; live stats
    supplies operational status. Combining them avoids incorrectly labeling
    all routers as unknown merely because inventory omitted live status.
    Return [gateway_device_dict, ...], including devices that are not
    assigned to any site. load_ssr_inventory() groups this list by site."""
    inventory = client.paginated('/api/v1/orgs/{}/inventory'.format(client.org),
                                 {'type': 'gateway'})
    live = client.paginated('/api/v1/orgs/{}/stats/devices'.format(client.org),
                            {'type': 'gateway', 'fields': '*'})
    # Device ID is preferred; MAC is a fallback for joining the two datasets.
    by_id = {str(d['id']): d for d in live if isinstance(d, dict) and d.get('id')}
    by_mac = {str(d['mac']).lower(): d for d in live if isinstance(d, dict) and d.get('mac')}
    # Pass 1: every inventory device, overlaid with its live stats if any.
    merged = []
    seen = set()
    for item in inventory:
        if not isinstance(item, dict):
            continue
        stat = by_id.get(str(item.get('id'))) or by_mac.get(str(item.get('mac', '')).lower()) or {}
        dev = dict(item)
        dev.update(stat)
        merged.append(dev)
        if dev.get('id'):
            seen.add(('id', str(dev['id'])))
        if dev.get('mac'):
            seen.add(('mac', str(dev['mac']).lower()))
    # Pass 2: add live-only devices that inventory did not return.
    for stat in live:
        if not isinstance(stat, dict):
            continue
        if ((stat.get('id') and ('id', str(stat['id'])) in seen)
                or (stat.get('mac') and ('mac', str(stat['mac']).lower()) in seen)):
            continue
        merged.append(stat)
    return merged


def load_ssr_inventory(client):
    """Return {site_id: [gateway_device_dict, ...]} for assigned SSRs.

    Built from merged_gateways(). Missing site IDs are not guessed, and
    the resulting map is shared by Options 1, 2, 3 and the site pickers."""
    # Group merged devices by site. Devices without a site_id (unassigned
    # inventory) are left out rather than guessed.
    by_site = {}
    for dev in merged_gateways(client):
        if dev.get('site_id'):
            by_site.setdefault(str(dev['site_id']), []).append(dev)
    return by_site


def site_status(routers):
    """Summarize the operational status of the SSRs assigned to a site.

    CONNECTED means at least one SSR reports connected/online.
    DISCONNECTED means every SSR explicitly reports disconnected/offline.
    UNKNOWN means routers exist but their statuses are inconclusive.
    NO SSR means no router was associated with the site in inventory."""
    if not routers:
        return 'NO SSR'
    statuses = [str(d.get('status') or '').strip().lower() for d in routers]
    if any(s in ('connected', 'online') for s in statuses):
        return 'CONNECTED'
    if statuses and all(s in ('disconnected', 'offline') for s in statuses):
        return 'DISCONNECTED'
    return 'UNKNOWN'


def clip(value, width):
    """Make a string safe for one terminal table cell.

    Replace tabs and newlines with spaces. Shorten values longer than width
    and append an ellipsis to keep columns visually aligned."""
    text = str(value).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    return text if len(text) <= width else text[:width - 3] + '...'


def print_site_menu(ordered, by_site):
    """Render the alphabetized, numbered SSR site-selection table.

    Print totals by connection state and a uniform row containing the site
    number, uppercase site name, status, and associated router names.
    Selection numbers correspond to the sorted site list used by Option 2."""
    width = 100
    print('\n' + '=' * width)
    print(' JUNIPER MIST SSR - SITE SELECTION'.ljust(width))
    print('=' * width)
    # Count sites per status for the summary line above the table.
    counts = {}
    for site in ordered:
        status = site_status(by_site.get(str(site['id']), []))
        counts[status] = counts.get(status, 0) + 1
    print(' TOTAL: {}  |  CONNECTED: {}  |  DISCONNECTED: {}  |  UNKNOWN: {}  |  NO SSR: {}'.format(
        len(ordered), counts.get('CONNECTED', 0), counts.get('DISCONNECTED', 0),
        counts.get('UNKNOWN', 0), counts.get('NO SSR', 0)))
    print('\n [0] ALL SITES     [A] ALL CONNECTED SSR SITES     [Q] RETURN TO MAIN MENU')
    print('-' * width)
    print(' {:<5} {:<37} {:<14} {}'.format('NO.', 'SITE NAME', 'STATUS', 'SSR ROUTER(S)'))
    print('-' * width)
    for index, site in enumerate(ordered, 1):
        routers = by_site.get(str(site['id']), [])
        names = ', '.join(sorted(
            str(d.get('name') or d.get('serial') or d.get('mac') or 'UNNAMED SSR')
            for d in routers)) or '-'
        print(' {:03d}   {:<37} {:<14} {}'.format(index,
              clip(site.get('name') or 'UNNAMED SITE', 37).upper(),
              site_status(routers), clip(names, 37)))
    print('-' * width)
    print(' STATUS: UNKNOWN means Mist did not provide a definitive connection state.')


def device_status(dev):
    """Return a device's Mist status in upper case, or UNKNOWN if absent."""
    return str(dev.get('status') or '').strip().upper() or 'UNKNOWN'


def device_name(dev):
    """Return the best available display name for a gateway device."""
    return str(dev.get('name') or dev.get('hostname') or dev.get('serial')
               or dev.get('mac') or 'UNNAMED SSR')


def norm_mac(value):
    """Normalize a MAC address to Mist's 12-character lower-case form.

    Accepts aa:bb:cc:dd:ee:ff, aa-bb-cc-dd-ee-ff, aabb.ccdd.eeff or
    aabbccddeeff. Returns '' when the text is not a MAC address."""
    text = re.sub(r'[\s:.\-]', '', str(value or '')).lower()
    return text if re.fullmatch(r'[0-9a-f]{12}', text) else ''


# Site settings are kept in memory (never on disk) for this many seconds, so
# options 1, 2, 3 and 8 run again within a menu session without re-reading
# every site. Errors and rejected responses are never cached.
SETTINGS_CACHE_SECONDS = 300


def site_settings(client, site_id):
    """GET one site's settings and confirm Mist returned a JSON object.

    A copy of a good response is reused for SETTINGS_CACHE_SECONDS, keyed
    by site ID, in client.settings_cache. Raises ValueError (handled per
    site by every caller) when the response is not an object, so one bad
    site never stops a whole scan."""
    cache = client.__dict__.setdefault('settings_cache', {})
    key = str(site_id)
    hit = cache.get(key)
    if hit and 0 <= time.time() - hit[0] < SETTINGS_CACHE_SECONDS:
        return copy.deepcopy(hit[1])
    settings = client.get('/api/v1/sites/{}/setting'.format(site_id)) or {}
    if not isinstance(settings, dict):
        cache.pop(key, None)
        raise ValueError('Unexpected site settings structure')
    cache[key] = (time.time(), copy.deepcopy(settings))
    return settings


def load_sites(client):
    """List organization sites sorted by name (ties broken by site ID).

    This is the same ordering used by Options 1 and 2, so site numbers
    shown by the new options match the Option 2 site table."""
    sites = client.paginated('/api/v1/orgs/{}/sites'.format(client.org))
    return sorted((s for s in sites if isinstance(s, dict) and s.get('id')),
                  key=lambda s: (str(s.get('name') or '').casefold(), str(s['id'])))


def print_site_list(ordered, by_site, indexes):
    """Print selected rows of the numbered site list used by pick_site()."""
    print_table([('NO.', 5), ('SITE NAME', 40), ('STATUS', 13), ('SSR ROUTER(S)', None)],
                [('{:03d}'.format(i + 1),
                  str(ordered[i].get('name') or 'UNNAMED SITE').upper(),
                  site_status(by_site.get(str(ordered[i]['id']), [])),
                  ', '.join(sorted(device_name(d) for d in by_site.get(str(ordered[i]['id']), []))))
                 for i in indexes])


def pick_site(ordered, by_site, allow_all=False, blank_all=False):
    """Ask the operator to choose one site; return it, 'ALL', or None.

    With blank_all=True (Option 10), pressing Enter at the prompt means
    every site and returns 'ALL'; Q still cancels.

    Accepted input:
        a site number          -> the numbered site (same numbers as Option 2)
        part of a site name    -> the site, if exactly one name matches;
                                  otherwise the matching sites are listed
        L                      -> list every site with its number
        ALL                    -> every site (only when allow_all is True)
        Q or blank at a prompt -> cancel and return to the main menu
    Name matching is case-insensitive; an exact name wins over partial ones."""
    if not ordered:
        print(' No sites were returned for this organization.')
        return None
    prompt = '\nSite number or name{}, L=list sites, Q=cancel: '.format(
        ', ALL=all sites' if allow_all else '')
    if blank_all:
        prompt = '\nSite number or name (Enter=all sites), L=list sites, Q=cancel: '
    while True:
        raw = input(prompt).strip()
        low = raw.casefold()
        if blank_all and low in ('', 'all'):
            return 'ALL'
        if low in ('', 'q', 'quit'):
            return None
        if allow_all and low == 'all':
            return 'ALL'
        if low == 'l':
            print_site_list(ordered, by_site, range(len(ordered)))
            continue
        if raw.isdigit():
            number = int(raw)
            if 1 <= number <= len(ordered):
                return ordered[number - 1]
            print(' Site number out of range. Enter 1 to {}.'.format(len(ordered)))
            continue
        names = [str(s.get('name') or '').casefold() for s in ordered]
        hits = ([i for i, n in enumerate(names) if n == low]
                or [i for i, n in enumerate(names) if low in n])
        if len(hits) == 1:
            return ordered[hits[0]]
        if not hits:
            print(' No site name contains "{}". Enter L to list all sites.'.format(raw))
            continue
        print(' {} sites match "{}". Enter the site number:'.format(len(hits), raw))
        print_site_list(ordered, by_site, hits[:30])
        if len(hits) > 30:
            print(' ... {} more. Refine the name to narrow the list.'.format(len(hits) - 30))



# ============================================================================
# SECTION F | OPTION 2: SITE VARIABLE REPORTS
# ============================================================================
# Menu option [2]. Shows a numbered site table, lets the operator pick one
# site, all sites, or all connected sites, then prints every site variable.
# ----------------------------------------------------------------------------
def list_all_site_variables(client):
    """Option 2: select sites and print their complete site-variable reports.

    Read all organization sites and merged gateway/live-status inventory.
    Show a stable alphabetical selection table. Accept a site number,
    0 (all sites), A (sites positively identified as connected), or Q.
    Retrieve selected sites' ``vars`` dictionaries, mask sensitive values,
    and print SSR metadata, variable counts, errors, and final totals.
    A missing status is UNKNOWN rather than DISCONNECTED."""
    # --- Step 1: load sites and SSR inventory, show the site table -----
    print('\nLoading organization sites, gateway inventory, and LIVE gateway statistics...')
    sites = client.paginated('/api/v1/orgs/{}/sites'.format(client.org))
    by_site = load_ssr_inventory(client)
    ordered = sorted((s for s in sites if isinstance(s, dict) and s.get('id')),
                     key=lambda s: (str(s.get('name') or '').casefold(), str(s['id'])))
    print_site_menu(ordered, by_site)
    # Preserve the numbering printed by print_site_menu for operator input.
    while True:
        choice = input('\nSelect site number, 0=ALL, A=CONNECTED, Q=cancel: ').strip().lower()
        if choice in ('q', 'quit'):
            return
        if choice == '0':
            selected = ordered
            break
        if choice == 'a':
            selected = [s for s in ordered
                        if site_status(by_site.get(str(s['id']), [])) == 'CONNECTED']
            if not selected:
                print('No sites positively identified as connected. '
                      'Check live Mist stats permissions.')
                continue
            break
        try:
            number = int(choice)
            if 1 <= number <= len(ordered):
                selected = [ordered[number - 1]]
                break
        except ValueError:
            pass
        print('Invalid selection. Enter a listed site number, 0, A, or Q.')
    # --- Step 2: print one report block per selected site --------------
    errors = []
    total_vars = 0
    rows = []   # Kept for menu option [E].
    print('\n' + '=' * 100)
    print(' SITE VARIABLE REPORT | {} SITE(S) SELECTED'.format(len(selected)))
    print('=' * 100)
    for index, site in enumerate(selected, 1):
        sid = str(site['id'])
        routers = by_site.get(sid, [])
        name = str(site.get('name') or 'UNNAMED SITE').upper()
        print('\n' + '-' * 100)
        print(' [{:03d}/{:03d}] {} | {}'.format(index, len(selected), name, site_status(routers)))
        print(' SITE ID: {}'.format(sid))
        if routers:
            # SSR header lines: name, model, serial and live status.
            for d in sorted(routers, key=lambda x: str(x.get('name') or '')):
                print(' SSR: {} | MODEL: {} | SERIAL: {} | STATUS: {}'.format(
                    d.get('name') or 'UNNAMED', d.get('model') or '-',
                    d.get('serial') or '-', str(d.get('status') or 'UNKNOWN').upper()))
        else:
            print(' SSR: NONE ASSIGNED')
        try:
            settings = site_settings(client, sid)
            variables = settings.get('vars') or {}
            if not isinstance(variables, dict):
                raise ValueError('Unexpected site variables structure')
            print(' VARIABLES: {}'.format(len(variables)))
            print(' ' + '-' * 98)
            if not variables:
                print(' (No site variables configured)')
            else:
                # Align the ':' column to the longest name, between 16 and 40 chars.
                key_width = min(40, max(16, max(len(str(k)) for k in variables)))
                for key in sorted(variables, key=lambda k: str(k).casefold()):
                    val = '[MASKED - SENSITIVE]' if sensitive(key) else display(variables[key])
                    print('   {:<{}} : {}'.format(str(key), key_width, val))
                    rows.append({'site': name, 'site_id': sid, 'status': site_status(routers),
                                 'variable': str(key), 'value': val})
            total_vars += len(variables)
        except (RuntimeError, ValueError, requests.RequestException) as exc:
            errors.append('{}: {}'.format(name, exc))
            print(' ERROR: Could not retrieve site variables ({})'.format(exc))
    # --- Step 3: summary totals and any per-site errors ----------------
    print('\n' + '=' * 100)
    print(' SUMMARY | SITES: {} | VARIABLES: {} | ERRORS: {}'.format(
        len(selected), total_vars, len(errors)))
    print('=' * 100)
    if errors:
        print('WARNING: Incomplete report:')
        for error in errors:
            print(' - {}'.format(error))
    record_result('OPTION 2', 'Site variables - {} site(s)'.format(len(selected)), rows)
    print('Read-only report complete.\n')



# ============================================================================
# SECTION G | TERMINAL PROGRESS DISPLAY
# ============================================================================
# A single, self-overwriting "Scanning site N of M" line used during long
# site scans (Options 1 and 3). Output stays clean when redirected to a file.
# ----------------------------------------------------------------------------
def progress(index, total):
    """Update one compact progress line while scanning sites.

    Interactive terminals understand the carriage-return escape ``\r``:
    it moves the cursor to the start of the SAME line without adding a new
    line. Rewriting a fixed-width message prevents previous digits or text
    from lingering. Avoid printing site names, which may be very long.

    When stdout is redirected to a file or pipe, carriage returns are not
    useful; emit only occasional newline-delimited progress checkpoints.
    """
    global PROGRESS_ACTIVE
    if sys.stdout.isatty():
        message = '  Scanning site {:>3} of {:<3} ...'.format(index, total)
        sys.stdout.write('\r' + message.ljust(38))
        sys.stdout.flush()
        PROGRESS_ACTIVE = True
    elif index == 1 or index == total or index % 20 == 0:
        print('  Scanning site {} of {} ...'.format(index, total))


def finish_progress():
    """Erase the progress counter before printing the final report.

    Only an interactive terminal needs its single progress line cleared.
    Do not print literal ``\\r`` or ``\\n`` text: those are two-character
    strings and will visibly accumulate across the operator's terminal.
    """
    global PROGRESS_ACTIVE
    if sys.stdout.isatty():
        sys.stdout.write('\r' + (' ' * 38) + '\r')
        sys.stdout.flush()
    PROGRESS_ACTIVE = False



# ============================================================================
# SECTION H | NETWORK HELPERS AND OPTION 3
# ============================================================================
# Menu option [3]. Finds organization WAN networks whose subnet exactly
# equals the operator's CIDR, then looks for explicit evidence of which sites
# use them.
#   resolve_site_tokens() -> {{VAR}} substitution helper (reserved; unused).
#   network_subnet()      -> parse a stored subnet string safely.
#   network_users()       -> read GUI "Users" from the API "tenants" field.
#   references_network()  -> search config for explicit network references.
#   network_lookup()      -> the interactive option itself.
# ----------------------------------------------------------------------------
def resolve_site_tokens(value, variables):
    """Replace simple {{VARIABLE_NAME}} placeholders in a string.

    Values come from a supplied site-variable mapping. Secret-like names
    are replaced with [REDACTED]; unresolved names are left untouched.
    This helper is present for future use; Option 3 does not currently
    apply it to all network definitions or infer missing site usage."""
    import re
    if not isinstance(value, str):
        return value
    def replace(match):
        """Substitute one {{VARIABLE}} with its site value, if known."""
        key = match.group(1)
        if sensitive(key):
            return '[REDACTED]'
        return str(variables.get(key, match.group(0)))
    return re.sub(r'\{\{([A-Za-z0-9_-]+)\}\}', replace, value)


def network_subnet(value):
    """Parse a stored subnet as an IPv4 network, or return None.

    Use strict=False for configuration values that may include host bits.
    The user-facing Option 3 input is validated separately with strict=True
    to require a canonical network address and prefix length."""
    if not isinstance(value, str):
        return None
    try:
        return ipaddress.IPv4Network(value.strip(), strict=False)
    except (ValueError, ipaddress.AddressValueError):
        return None


def network_users(net):
    """Extract the GUI's WAN Network Users from the API's `tenants` field.

    IMPORTANT - MIST TERMINOLOGY:
        The GUI calls these objects "Users", but the documented organization
        Network API serializes them as `tenants`, a mapping keyed by user name.
        For example:
            "tenants": {
                "BRANCH_USER": {"addresses": ["10.20.0.0/24"]}
            }

        The former implementation checked `user` and then `users`, neither
        of which is the documented field for this endpoint. That caused a
        false "NONE RETURNED" message even for populated GUI Users.

    COMPATIBILITY:
        Prefer `tenants`, and accept `users` as a fallback if returned by
        another API version. Keep the original tenant/user name and show
        its `addresses` field. No requests are sent by this helper.

    SECURITY:
        These are WAN network identities, not administrator accounts.
        Their names do not establish a site's identity.
    """
    raw = net.get('tenants')
    if raw is None:
        raw = net.get('users')
    results = []
    if isinstance(raw, dict):
        for name, detail in sorted(raw.items(), key=lambda pair: str(pair[0]).lower()):
            addresses = []
            if isinstance(detail, dict):
                addresses = (detail.get('addresses') or detail.get('ips')
                             or detail.get('ip_prefixes') or detail.get('prefixes') or [])
            if isinstance(addresses, str):
                addresses = [addresses]
            if not isinstance(addresses, (list, tuple)):
                addresses = []
            results.append((str(name), ', '.join(str(item) for item in addresses)))
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                results.append((item, ''))
            elif isinstance(item, dict):
                name = (item.get('name') or item.get('user') or item.get('tenant')
                        or '(UNNAMED USER)')
                addresses = (item.get('addresses') or item.get('ips')
                             or item.get('ip_prefixes') or [])
                if isinstance(addresses, str):
                    addresses = [addresses]
                if not isinstance(addresses, (list, tuple)):
                    addresses = []
                results.append((str(name), ', '.join(str(v) for v in addresses)))
    return results


def references_network(obj, name, net_id):
    """Find explicit network references in gateway/template config.

    Only search network-specific configuration keys; do not use free-text
    matching across the entire JSON document (which causes false positives).
    """
    network_keys = ('networks', 'network', 'network_id', 'network_ids',
                    'network_name', 'lan_network', 'lan_networks')
    def matches(value):
        """True when a config value names this network."""
        if isinstance(value, str):
            return value == name or (bool(net_id) and value == net_id)
        if isinstance(value, list):
            return any(matches(item) for item in value)
        if isinstance(value, dict):
            if name in value or (net_id and net_id in value):
                return True
            return any(matches(value.get(k)) for k in ('name', 'id', 'network', 'network_id'))
        return False
    def walk(value):
        """Search nested config dictionaries and lists for the network."""
        if isinstance(value, list):
            return any(walk(item) for item in value)
        if not isinstance(value, dict):
            return False
        for key, child in value.items():
            if key in network_keys and matches(child):
                return True
            if isinstance(child, (dict, list)) and walk(child):
                return True
        return False
    return walk(obj)


def network_lookup(client):
    """Option 3: exact subnet lookup and evidence-based site correlation.

    Organization > WAN > Networks shows GUI Users, stored in API `tenants`. These
    users are network identities/sub-prefixes, not site membership records.
    Determine actual site usage through direct site references, assigned
    gateway templates, and site gateway configuration where available.
    Mark unknown associations honestly rather than guessing from a user.
    """
    print('\n' + '=' * 92)
    print(' OPTION 3 | ORGANIZATION WAN NETWORK - IPv4 SUBNET LOOKUP')
    print('=' * 92)
    # --- Step 1: validate the subnet ------------------------------------
    # strict=True rejects host bits, e.g. 192.168.1.5/24 is refused.
    raw = input('Enter IPv4 subnet (example 192.168.1.0/24): ').strip()
    try:
        target = ipaddress.IPv4Network(raw, strict=True)
    except ValueError:
        print('Invalid subnet. Use a canonical IPv4 network such as 192.168.1.0/24.')
        return

    # --- Step 2: find WAN networks whose subnet equals the target -------
    # A network may store its prefix in 'subnet' (string) or 'subnets'
    # (string, list of strings, or list of {'subnet': ...} objects).
    print('\nLoading organization WAN network definitions...')
    networks = client.paginated('/api/v1/orgs/{}/networks'.format(client.org))
    matches = []
    for net in networks:
        if not isinstance(net, dict):
            continue
        candidates = [net.get('subnet')]
        subnets = net.get('subnets')
        if isinstance(subnets, list):
            candidates.extend(subnets)
        elif isinstance(subnets, str):
            candidates.append(subnets)
        for candidate in candidates:
            value = candidate.get('subnet') if isinstance(candidate, dict) else candidate
            if network_subnet(value) == target:
                matches.append(net)
                break

    print('\n' + '=' * 92)
    print(' SUBNET: {} | MATCHING WAN NETWORKS: {}'.format(target, len(matches)))
    print('=' * 92)
    if not matches:
        print(' No exact organization WAN Network match found.')
        record_result('OPTION 3', 'WAN network lookup - {}'.format(target), [])
        return

    # --- Step 3: load context needed for site correlation ---------------
    # Only reached when at least one network matched, so a miss is fast.
    print('Loading sites, gateway templates, and assigned SSR inventory...')
    sites = client.paginated('/api/v1/orgs/{}/sites'.format(client.org))
    templates = client.paginated('/api/v1/orgs/{}/gatewaytemplates'.format(client.org))
    by_site = load_ssr_inventory(client)
    templates_by_id = {str(t['id']): t for t in templates if isinstance(t, dict) and t.get('id')}
    ordered = sorted((x for x in sites if isinstance(x, dict) and x.get('id')),
                     key=lambda x: str(x.get('name') or '').casefold())
    associations = {str(net.get('id') or net.get('name')): [] for net in matches}
    errors = []

    # --- Step 4: gather evidence at each site ---------------------------
    # For each site: read site settings, read each SSR's device config,
    # and collect every gateway template ID that applies to the site.
    for index, site in enumerate(ordered, 1):
        progress(index, len(ordered))
        sid = str(site['id'])
        try:
            setting = site_settings(client, sid)
        except (RuntimeError, ValueError, requests.RequestException) as exc:
            errors.append('{}: {}'.format(site.get('name') or sid, exc))
            continue
        template_ids = set()
        for template_id in (setting.get('gatewaytemplate_id'), site.get('gatewaytemplate_id')):
            if template_id:
                template_ids.add(str(template_id))
        configs = []
        for router in by_site.get(sid, []):
            if router.get('id'):
                try:
                    cfg = client.get('/api/v1/sites/{}/devices/{}'.format(sid, router['id']))
                    if isinstance(cfg, dict):
                        configs.append(cfg)
                        if cfg.get('gatewaytemplate_id'):
                            template_ids.add(str(cfg['gatewaytemplate_id']))
                except (RuntimeError, ValueError, requests.RequestException) as exc:
                    errors.append('{} gateway {}: {}'.format(
                        site.get('name') or sid, router.get('name') or router['id'], exc))
        # Evidence rules, in order (any one is enough to list the site):
        #   a) the network object itself carries this site_id;
        #   b) an assigned gateway template explicitly references the network;
        #   c) a site SSR's device configuration explicitly references it.
        for net in matches:
            name = str(net.get('name') or '')
            nid = str(net.get('id') or '')
            reasons = []
            if str(net.get('site_id') or '') == sid:
                reasons.append('DIRECT NETWORK SITE ID')
            for template_id in sorted(template_ids):
                template = templates_by_id.get(template_id)
                if template and references_network(template, name, nid):
                    reasons.append('ASSIGNED GATEWAY TEMPLATE {}'.format(template_id))
            for cfg in configs:
                if references_network(cfg, name, nid):
                    reasons.append('SITE SSR GATEWAY CONFIGURATION')
                    break
            if reasons:
                key = str(net.get('id') or net.get('name'))
                associations[key].append((site, reasons))
    finish_progress()

    # --- Step 5: print one block per matching network ------------------
    for number, net in enumerate(
            sorted(matches, key=lambda x: str(x.get('name') or '').casefold()), 1):
        name = str(net.get('name') or 'UNNAMED NETWORK')
        nid = str(net.get('id') or '')
        print('\n' + '-' * 92)
        print(' [{:02d}] NETWORK: {}'.format(number, name.upper()))
        print('      SUBNET     : {}'.format(target))
        print('      VLAN ID    : {}'.format(
            net.get('vlan_id') if net.get('vlan_id') is not None else 'NOT SET'))
        print('      NETWORK ID : {}'.format(nid or 'NOT AVAILABLE'))
        users = network_users(net)
        if users:
            print('      USERS ({}):'.format(len(users)))
            for username, prefixes in users:
                print('        - {}{}'.format(
                    username, ' | ADDRESSES: {}'.format(prefixes) if prefixes else ''))
        else:
            print('      USERS      : NONE PRESENT IN API TENANTS/USERS FIELDS')
        sites_found = associations.get(str(net.get('id') or net.get('name')), [])
        if sites_found:
            print('      ASSOCIATED SITES ({}):'.format(len(sites_found)))
            for site, reasons in sites_found:
                print('        - {}'.format(str(site.get('name') or 'UNNAMED SITE').upper()))
                # Keep site identity and the evidence trail on separate lines.
                # The evidence may contain multiple template/device references;
                # splitting the labels avoids an excessively wide terminal row.
                print('          SITE ID  : {}'.format(site['id']))
                print('          EVIDENCE : {}'.format('; '.join(reasons)))
        else:
            print('      ASSOCIATED SITES: NOT VERIFIED FROM CONFIGURATION REFERENCES')
            print('      NOTE: WAN Users identify network sources, not physical Mist sites.')
        print('-' * 92)
    # --- Step 6: error summary (first 15 shown) -------------------------
    if errors:
        print('\n WARNING: {} API query error(s); '
              'site association results may be incomplete.'.format(len(errors)))
        for message in errors[:15]:
            print('   - {}'.format(message))
        if len(errors) > 15:
            print('   ... {} additional error(s)'.format(len(errors) - 15))
    # Keep one row per network/site pair for menu option [E].
    rows = []
    for net in matches:
        users = '; '.join(u if not p else '{} ({})'.format(u, p) for u, p in network_users(net))
        for site, reasons in (associations.get(str(net.get('id') or net.get('name')), [])
                              or [(None, [])]):
            rows.append({'network': net.get('name') or '', 'network_id': net.get('id') or '',
                         'subnet': str(target), 'vlan_id': net.get('vlan_id'), 'users': users,
                         'site': (site or {}).get('name') or '',
                         'site_id': (site or {}).get('id') or '',
                         'evidence': '; '.join(reasons)})
    record_result('OPTION 3', 'WAN network lookup - {}'.format(target), rows)
    print('\nRead-only network lookup complete.\n')


# ============================================================================
# SECTION I | OPTION 4: SSR HEALTH SNAPSHOT BY SITE
# ============================================================================
# Menu option [4]. One screen per site answering "is this SSR healthy?":
# status, model, firmware, uptime, last seen, CPU/memory and every WAN port.
#   wan_ports()           -> WAN interface rows from a device's if_stat.
#   cpu_memory()          -> "12% / 47%" from cpu_stat and memory_stat.
#   ssr_health_snapshot() -> the interactive option itself.
# ----------------------------------------------------------------------------
def wan_ports(dev):
    """Return [(port, wan_name, state, addresses), ...] for WAN interfaces.

    Mist gateway statistics expose interfaces in 'if_stat', a dictionary
    keyed by interface name. An interface is treated as WAN when its
    port_usage is 'wan' or it carries a wan_name. State is UP or DOWN from
    the 'up' flag, or UNKNOWN when Mist did not report it."""
    rows = []
    interfaces = dev.get('if_stat') or {}
    if not isinstance(interfaces, dict):
        return rows
    for ifname in sorted(interfaces):
        stat = interfaces[ifname]
        if not isinstance(stat, dict):
            continue
        if str(stat.get('port_usage') or '').lower() != 'wan' and not stat.get('wan_name'):
            continue
        up = stat.get('up')
        state = 'UP' if up is True else 'DOWN' if up is False else 'UNKNOWN'
        ips = as_list(stat.get('ips'))
        rows.append((str(stat.get('port_id') or ifname), str(stat.get('wan_name') or '-'),
                     state, ', '.join(str(ip) for ip in ips) or '-'))
    return rows


def cpu_memory(dev):
    """Return 'CPU% / MEM%' from Mist cpu_stat/memory_stat, '-' if absent."""
    cpu = dev.get('cpu_stat') if isinstance(dev.get('cpu_stat'), dict) else {}
    mem = dev.get('memory_stat') if isinstance(dev.get('memory_stat'), dict) else {}
    cpu_used = None
    if cpu.get('idle') is not None:
        try:
            cpu_used = 100 - float(cpu['idle'])
        except (TypeError, ValueError):
            cpu_used = None
    return '{} / {}'.format(fmt_number(cpu_used, '%', 0), fmt_number(mem.get('usage'), '%', 0))


def ssr_health_snapshot(client):
    """Option 4: print a health snapshot for every SSR at one site.

    1. Load sites and the merged SSR inventory, then let the operator pick
       a site (number, name, or L to list).
    2. GET the site's live gateway statistics and overlay them on the
       inventory record of each SSR (inventory supplies serial/model).
    3. Print one block per SSR and a one-line HEALTH verdict:
           OK         -> connected and every reported WAN port is up
           ATTENTION  -> connected, but one or more WAN ports are down
           CRITICAL   -> the SSR is not reporting connected
    If site statistics cannot be read, the organization statistics already
    loaded in step 1 are used instead and a warning is printed."""
    title_block('OPTION 4 | SSR HEALTH SNAPSHOT BY SITE')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    site = pick_site(ordered, by_site)
    if site is None:
        return
    sid = str(site['id'])
    site_name = str(site.get('name') or 'UNNAMED SITE').upper()
    print(' Loading live gateway statistics for {}...'.format(site_name))

    # --- Step 2: overlay live site statistics on the inventory records ---
    devices = {}
    for dev in by_site.get(sid, []):
        devices[norm_mac(dev.get('mac')) or str(dev.get('id'))] = dict(dev)
    try:
        live = client.paginated('/api/v1/sites/{}/stats/devices'.format(sid), {'type': 'gateway'})
    except (RuntimeError, ValueError, requests.RequestException) as exc:
        print(' WARNING: Site statistics unavailable ({}). Showing organization data.'.format(exc))
        live = []
    for stat in live:
        if isinstance(stat, dict):
            devices.setdefault(norm_mac(stat.get('mac')) or str(stat.get('id')), {}).update(stat)
    routers = sorted(devices.values(), key=lambda d: device_name(d).casefold())

    # --- Step 3: print one block per SSR -----------------------------------
    title_block('SSR HEALTH SNAPSHOT | {}'.format(site_name),
                'SITE ID: {}  |  SITE STATUS: {}  |  SSR COUNT: {}'.format(
                    sid, site_status(routers), len(routers)))
    rows = []
    if not routers:
        print(' No SSR is assigned to this site in Mist inventory.')
    for index, dev in enumerate(routers, 1):
        status = device_status(dev)
        ports = wan_ports(dev)
        down = [p for p in ports if p[2] != 'UP']
        if status not in ('CONNECTED', 'ONLINE'):
            verdict = 'CRITICAL - SSR is not reporting connected to Mist'
        elif down:
            verdict = 'ATTENTION - {} WAN port(s) not up: {}'.format(
                len(down), ', '.join(p[0] for p in down))
        elif not ports:
            verdict = 'OK - connected (no WAN port statistics reported)'
        else:
            verdict = 'OK - connected, all WAN ports up'
        print('-' * WIDTH)
        label = ' [{}/{}] {}'.format(index, len(routers), device_name(dev).upper())
        print('{}STATUS : {}'.format(label.ljust(WIDTH - 22), status))
        print('-' * WIDTH)
        pair = '   {:<11}: {:<34}{:<11}: {}'
        print(pair.format('MODEL', clip(dev.get('model') or '-', 34),
                          'SERIAL', dev.get('serial') or '-'))
        print(pair.format('FIRMWARE', clip(dev.get('version') or '-', 34),
                          'MAC', dev.get('mac') or '-'))
        print(pair.format('UPTIME', fmt_duration(dev.get('uptime')),
                          'MGMT IP', dev.get('ip') or '-'))
        print('   {:<11}: {}'.format('LAST SEEN', fmt_time(dev.get('last_seen'), with_age=True)))
        print('   {:<11}: {}'.format('CPU / MEM', cpu_memory(dev)))
        if ports:
            print('   {:<11}: {} UP / {} NOT UP'.format(
                'WAN PORTS', len(ports) - len(down), len(down)))
            print_table([('PORT', 14), ('WAN NAME', 22), ('STATE', 8), ('ADDRESS', None)],
                        ports, indent=5)
        else:
            print('   {:<11}: NONE REPORTED'.format('WAN PORTS'))
        print('   {:<11}: {}'.format('HEALTH', verdict))
        rows.append({'site': site_name, 'site_id': sid, 'ssr': device_name(dev),
                     'serial': dev.get('serial') or '', 'mac': dev.get('mac') or '',
                     'model': dev.get('model') or '', 'firmware': dev.get('version') or '',
                     'status': status, 'uptime': fmt_duration(dev.get('uptime')),
                     'last_seen': fmt_time(dev.get('last_seen')), 'mgmt_ip': dev.get('ip') or '',
                     'wan_up': len(ports) - len(down), 'wan_not_up': len(down),
                     'wan_ports': '; '.join('{} {} {}'.format(p[0], p[1], p[2]) for p in ports),
                     'health': verdict})
    print('=' * WIDTH)
    print(' Times shown in {}. Read-only snapshot complete.\n'.format(local_zone()))
    record_result('OPTION 4', 'SSR health snapshot - {}'.format(site_name), rows)


# ============================================================================
# SECTION J | OPTION 5: DEVICE LOOKUP BY SERIAL, MAC OR HOSTNAME
# ============================================================================
# Menu option [5]. Find an SSR anywhere in the organization from whatever
# identifier the caller has, and show where it lives and how it is doing.
# Unassigned inventory (no site) is included, which answers "is this box
# even claimed / assigned?" on a turn-up call.
# ----------------------------------------------------------------------------
def device_lookup(client):
    """Option 5: locate SSRs by serial number, MAC address or hostname.

    Matching rules (case-insensitive):
        EXACT   -> serial equal, MAC equal (any common MAC format), or name
                   equal. If any exact match exists only those are shown.
        PARTIAL -> otherwise, names/serials containing the text (max 25).
    For each device print identity, site, gateway template, status, firmware,
    uptime and last seen. Gateway template names are resolved from the
    organization template list when the token is allowed to read it."""
    title_block('OPTION 5 | DEVICE LOOKUP - SERIAL / MAC / HOSTNAME')
    raw = input('Enter serial number, MAC address, or hostname: ').strip()
    if not raw:
        print('No search entered; returning to menu.')
        return
    print(' Loading gateway inventory, live statistics, sites, and templates...')
    devices = merged_gateways(client)
    sites = {str(s['id']): s for s in load_sites(client)}
    try:
        templates = {str(t['id']): t for t in client.paginated(
            '/api/v1/orgs/{}/gatewaytemplates'.format(client.org))
            if isinstance(t, dict) and t.get('id')}
    except (RuntimeError, ValueError, requests.RequestException):
        templates = {}

    # --- Match the operator's text against serial, MAC and name -----------
    query = raw.casefold()
    mac = norm_mac(raw)
    exact, partial = [], []
    for dev in devices:
        serial = str(dev.get('serial') or '').casefold()
        name = str(dev.get('name') or dev.get('hostname') or '').casefold()
        if ((serial and serial == query) or (mac and norm_mac(dev.get('mac')) == mac)
                or (name and name == query)):
            exact.append(dev)
        elif query in serial or query in name:
            partial.append(dev)
    found = exact or partial[:25]
    match_type = 'EXACT' if exact else 'PARTIAL'

    title_block('DEVICE LOOKUP | {} | MATCHES: {}{}'.format(
        raw, len(found), ' ({})'.format(match_type) if found else ''))
    rows = []
    if not found:
        print(' No SSR in this organization matches that serial, MAC, or hostname.')
        print(' Tip: check for typos, or search part of the hostname.')
    for index, dev in enumerate(sorted(found, key=lambda d: device_name(d).casefold()), 1):
        sid = str(dev.get('site_id') or '')
        site = sites.get(sid)
        site_label = str(site.get('name') or 'UNNAMED SITE').upper() if site else (
            'NOT ASSIGNED TO A SITE (org inventory only)' if not sid
            else 'SITE NOT VISIBLE TO THIS TOKEN')
        template_id = str((site or {}).get('gatewaytemplate_id') or '')
        if template_id:
            template = templates.get(template_id)
            template_label = ('{} ({})'.format(template.get('name'), template_id) if template
                              else template_id)
        else:
            template_label = 'NONE ASSIGNED TO SITE'
        print(' [{:02d}] {}'.format(index, device_name(dev).upper()))
        for label, value in (('SERIAL', dev.get('serial') or '-'),
                             ('MAC', dev.get('mac') or '-'),
                             ('MODEL', dev.get('model') or '-'),
                             ('STATUS', device_status(dev)),
                             ('SITE', site_label),
                             ('SITE ID', sid or '-'),
                             ('TEMPLATE', template_label),
                             ('FIRMWARE', dev.get('version') or '-'),
                             ('MGMT IP', dev.get('ip') or '-'),
                             ('UPTIME', fmt_duration(dev.get('uptime'))),
                             ('LAST SEEN', fmt_time(dev.get('last_seen'), with_age=True))):
            print('      {:<10}: {}'.format(label, value))
        print('-' * WIDTH)
        rows.append({'query': raw, 'match': match_type, 'ssr': device_name(dev),
                     'serial': dev.get('serial') or '', 'mac': dev.get('mac') or '',
                     'model': dev.get('model') or '', 'status': device_status(dev),
                     'site': site_label, 'site_id': sid, 'gateway_template': template_label,
                     'firmware': dev.get('version') or '', 'mgmt_ip': dev.get('ip') or '',
                     'uptime': fmt_duration(dev.get('uptime')),
                     'last_seen': fmt_time(dev.get('last_seen'))})
    if match_type == 'PARTIAL' and len(partial) > 25:
        print(' {} additional partial matches not shown. Refine the search.'.format(
            len(partial) - 25))
    print(' Read-only lookup complete.\n')
    record_result('OPTION 5', 'Device lookup - {}'.format(raw), rows)


# ============================================================================
# SECTION K | OPTION 6: ALARMS AND RECENT EVENTS
# ============================================================================
# Menu option [6]. "What has this site / SSR been complaining about?"
# Alarms come from the site alarm search; events from the site device event
# search, restricted to gateways. Both use a look-back window in hours.
# ----------------------------------------------------------------------------
SEVERITY_ORDER = {'critical': 0, 'major': 1, 'minor': 2, 'warn': 3, 'warning': 3, 'info': 4}


def ask_hours():
    """Prompt for a look-back window; return hours, or None to cancel."""
    prompt = 'Time window in hours (1-{}) [{}]: '.format(EVENT_WINDOW_MAX_HOURS,
                                                        EVENT_WINDOW_DEFAULT_HOURS)
    while True:
        raw = input(prompt).strip().lower()
        if not raw:
            return EVENT_WINDOW_DEFAULT_HOURS
        if raw in ('q', 'quit'):
            return None
        if raw.isdigit() and 1 <= int(raw) <= EVENT_WINDOW_MAX_HOURS:
            return int(raw)
        print(' Enter a whole number from 1 to {}, or Q to cancel.'.format(EVENT_WINDOW_MAX_HOURS))


def alarms_and_events(client):
    """Option 6: list alarms and recent gateway events for a site or SSR.

    1. Pick a site, then optionally one SSR at that site (default: all).
    2. Pick a time window (default 24 hours, max 7 days).
    3. GET /sites/{id}/alarms/search and /sites/{id}/devices/events/search
       for that window (search pagination via MistClient.search()).
    4. Print UNACKNOWLEDGED alarms by severity then most recent, a count of
       acknowledged alarms, then the most recent events (newest first).
    When one SSR is chosen, alarms are kept only if they name its MAC or
    hostname, and events are requested for its MAC."""
    title_block('OPTION 6 | ALARMS AND RECENT EVENTS')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    site = pick_site(ordered, by_site)
    if site is None:
        return
    sid = str(site['id'])
    site_name = str(site.get('name') or 'UNNAMED SITE').upper()
    routers = sorted(by_site.get(sid, []), key=lambda d: device_name(d).casefold())

    # --- Step 1b: optional single-SSR scope ---------------------------------
    target = None
    if len(routers) > 1:
        print('\n SSRs at {}:'.format(site_name))
        print('   [0] ALL SSRs AT THIS SITE (default)')
        for i, dev in enumerate(routers, 1):
            print('   [{}] {}  ({})'.format(i, device_name(dev), dev.get('mac') or 'no MAC'))
        choice = input('Select SSR [0]: ').strip()
        if choice.isdigit() and 1 <= int(choice) <= len(routers):
            target = routers[int(choice) - 1]
    hours = ask_hours()
    if hours is None:
        return

    end = int(time.time())
    start = end - hours * 3600
    scope = device_name(target).upper() if target else 'ALL SSRs'
    mac = norm_mac(target.get('mac')) if target else ''
    print(' Searching alarms and events for {} / {} (last {}h)...'.format(site_name, scope, hours))
    alarms, alarms_cut = client.search('/api/v1/sites/{}/alarms/search'.format(sid),
                                       {'start': start, 'end': end, 'limit': 100})
    event_params = {'start': start, 'end': end, 'limit': 100, 'device_type': 'gateway'}
    if mac:
        event_params['mac'] = mac
    events, events_cut = client.search(
        '/api/v1/sites/{}/devices/events/search'.format(sid), event_params)

    # --- Step 3b: device scope filter for alarms ------------------------------
    names = {norm_mac(d.get('mac')): device_name(d) for d in routers if norm_mac(d.get('mac'))}
    alarms = [a for a in alarms if isinstance(a, dict)]
    if target:
        wanted_name = device_name(target).casefold()
        alarms = [a for a in alarms
                  if mac in [norm_mac(m) for m in as_list(a.get('macs'))]
                  or wanted_name in [str(h).casefold() for h in as_list(a.get('hostnames'))]]
    active = [a for a in alarms if not a.get('acked')]
    active.sort(key=lambda a: (SEVERITY_ORDER.get(str(a.get('severity') or '').lower(), 9),
                               -as_number(a.get('last_seen') or a.get('timestamp'))))
    events = sorted((e for e in events if isinstance(e, dict)),
                    key=lambda e: -as_number(e.get('timestamp')))

    # --- Step 4: print -------------------------------------------------------
    title_block('ALARMS AND EVENTS | {} | {}'.format(site_name, scope),
                'WINDOW: last {}h ({} to {})  |  ACTIVE ALARMS: {}  |  EVENTS: {}'.format(
                    hours, fmt_time(start)[5:16], fmt_time(end)[5:16], len(active), len(events)))
    print('\n ACTIVE (UNACKNOWLEDGED) ALARMS')
    if active:
        print_table([('LAST SEEN', 19), ('SEVERITY', 9), ('ALARM TYPE', 28), ('COUNT', 5),
                     ('DEVICE(S)', None)],
                    [(fmt_time(a.get('last_seen') or a.get('timestamp')),
                      str(a.get('severity') or '-').upper(), a.get('type') or '-',
                      a.get('count') or 1,
                      ', '.join(str(h) for h in as_list(a.get('hostnames'))) or
                      ', '.join(names.get(norm_mac(m), str(m))
                                for m in as_list(a.get('macs'))) or '-')
                     for a in active])
    else:
        print('   None in this window.')
    acked = len(alarms) - len(active)
    if acked:
        print('   ({} acknowledged alarm(s) in this window not listed.)'.format(acked))
    print('\n RECENT GATEWAY EVENTS (newest first{})'.format(
        ', {} of {} shown'.format(EVENTS_SHOWN, len(events)) if len(events) > EVENTS_SHOWN else ''))
    if events:
        print_table([('TIME', 19), ('SSR', 16), ('EVENT TYPE', 24), ('DETAIL', None)],
                    [(fmt_time(e.get('timestamp')),
                      names.get(norm_mac(e.get('mac')), e.get('mac') or '-'),
                      e.get('type') or '-', e.get('text') or '')
                     for e in events[:EVENTS_SHOWN]], wrap=True)
    else:
        print('   None in this window.')
    if alarms_cut or events_cut:
        print('\n NOTE: Results were limited for speed; shorten the window to see everything.')
    print('=' * WIDTH)
    print(' Times shown in {}. Read-only search complete.\n'.format(local_zone()))
    rows = [{'record': 'alarm', 'site': site_name,
             'time': fmt_time(a.get('last_seen') or a.get('timestamp')),
             'severity': str(a.get('severity') or '').upper(), 'type': a.get('type') or '',
             'count': a.get('count') or 1, 'acknowledged': bool(a.get('acked')),
             'devices': ', '.join(str(h) for h in as_list(a.get('hostnames'))), 'detail': ''}
            for a in alarms]
    rows += [{'record': 'event', 'site': site_name, 'time': fmt_time(e.get('timestamp')),
              'severity': '', 'type': e.get('type') or '', 'count': 1, 'acknowledged': '',
              'devices': names.get(norm_mac(e.get('mac')), e.get('mac') or ''),
              'detail': e.get('text') or ''}
             for e in events]
    record_result('OPTION 6',
                  'Alarms and events - {} - {} - last {}h'.format(site_name, scope, hours), rows)


# ============================================================================
# SECTION L | OPTION 7: WAN PEER PATH STATUS
# ============================================================================
# Menu option [7]. SSR peer paths are the SVR/IPsec paths between a local
# WAN port and a peer router. Mist reports each with up/down, latency, loss,
# jitter and MOS. Choose one site for every path there, or ALL for an
# organization-wide list of paths that are down or degraded.
# ----------------------------------------------------------------------------
def path_state(path):
    """Classify a peer path as DOWN, DEGRADED or UP.

    DEGRADED means Mist reports the path up but latency, loss or jitter is
    above the PEER_* thresholds in Section B."""
    if not path.get('up'):
        return 'DOWN'
    for field, limit in (('latency', PEER_LATENCY_MS), ('loss', PEER_LOSS_PCT),
                         ('jitter', PEER_JITTER_MS)):
        try:
            if float(path.get(field) or 0) > limit:
                return 'DEGRADED'
        except (TypeError, ValueError):
            continue
    return 'UP'


def peer_path_status(client):
    """Option 7: show SSR WAN peer path state for one site or the org.

    GET /orgs/{org}/stats/vpn_peers/search, filtered by site_id for one
    site. Paths are sorted DOWN, DEGRADED, UP, then by router and port. In
    ALL mode only DOWN and DEGRADED paths are printed, grouped by site."""
    title_block('OPTION 7 | WAN PEER PATH STATUS (SSR)')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    site = pick_site(ordered, by_site, allow_all=True)
    if site is None:
        return
    org_wide = site == 'ALL'
    params = {'limit': 1000}
    if not org_wide:
        params['site_id'] = str(site['id'])
    scope = ('ALL SITES (DOWN / DEGRADED ONLY)' if org_wide
             else str(site.get('name') or 'UNNAMED SITE').upper())
    print(' Loading peer path statistics for {}...'.format(scope))
    paths, truncated = client.search(
        '/api/v1/orgs/{}/stats/vpn_peers/search'.format(client.org), params)
    paths = [p for p in paths if isinstance(p, dict)]
    site_names = {str(s['id']): str(s.get('name') or 'UNNAMED SITE').upper() for s in ordered}
    rank = {'DOWN': 0, 'DEGRADED': 1, 'UP': 2}
    paths.sort(key=lambda p: (site_names.get(str(p.get('site_id')), ''), rank[path_state(p)],
                              str(p.get('router_name') or ''), str(p.get('port_id') or '')))
    counts = {'UP': 0, 'DOWN': 0, 'DEGRADED': 0}
    for path in paths:
        counts[path_state(path)] += 1

    title_block('WAN PEER PATHS | {}'.format(scope),
                'PATHS: {}  |  UP: {}  |  DEGRADED: {}  |  DOWN: {}'.format(
                    len(paths), counts['UP'], counts['DEGRADED'], counts['DOWN']))
    shown = [p for p in paths if path_state(p) != 'UP'] if org_wide else paths
    columns = [('ROUTER', 16), ('WAN PORT', 9), ('PEER ROUTER', 16), ('PEER PORT', 9), ('STATE', 8),
               ('LATENCY', 7), ('LOSS', 5), ('JITTER', 6), ('MOS', None)]

    def row(p):
        """Return the table cells for one peer path."""
        return (p.get('router_name') or '-', p.get('port_id') or '-',
                p.get('peer_router_name') or '-', p.get('peer_port_id') or '-', path_state(p),
                fmt_number(p.get('latency'), 'ms', 0), fmt_number(p.get('loss'), '%'),
                fmt_number(p.get('jitter'), 'ms', 0), fmt_number(p.get('mos')))
    if not shown:
        print(' No peer paths reported.' if not paths
              else ' All {} peer paths are UP.'.format(len(paths)))
    elif org_wide:
        for sid in sorted({str(p.get('site_id')) for p in shown},
                          key=lambda s: site_names.get(s, s)):
            print('\n SITE: {}'.format(site_names.get(sid, 'SITE ' + sid)))
            print_table(columns, [row(p) for p in shown if str(p.get('site_id')) == sid])
    else:
        print_table(columns, [row(p) for p in shown])
    print('\n DEGRADED = up, but latency > {} ms, loss > {}% or jitter > {} ms.'.format(
        PEER_LATENCY_MS, PEER_LOSS_PCT, PEER_JITTER_MS))
    if truncated:
        print(' NOTE: Result limit reached; choose a single site for a complete list.')
    print('=' * WIDTH)
    print(' Read-only peer path check complete.\n')
    record_result('OPTION 7', 'WAN peer paths - {}'.format(scope),
                  [{'site': site_names.get(str(p.get('site_id')), ''),
                    'router': p.get('router_name') or '', 'wan_port': p.get('port_id') or '',
                    'peer_router': p.get('peer_router_name') or '',
                    'peer_port': p.get('peer_port_id') or '', 'state': path_state(p),
                    'latency_ms': p.get('latency'), 'loss_pct': p.get('loss'),
                    'jitter_ms': p.get('jitter'), 'mos': p.get('mos'),
                    'uptime': fmt_duration(p.get('uptime'))} for p in shown])


# ============================================================================
# SECTION L2 | OPTION 9: ORG-WIDE HEALTH SWEEP
# ============================================================================
# Menu option [9]. The start-of-shift view: every site on one screen with
# its SSRs connected, WAN ports down, peer paths down or degraded, and
# critical alarms. Built from five org-level requests whatever the number
# of sites (plus extra pages for very large results): sites, gateway
# inventory, gateway stats, one peer path search and one alarm search.
# No per-site requests are made.
#   ssr_verdict()       -> Option 4's OK / ATTENTION / CRITICAL for one SSR.
#   org_health_sweep()  -> the interactive option itself.
# ----------------------------------------------------------------------------
SWEEP_ALARM_HOURS = 24           # Option 9: critical alarms in the last 24 hours.
VERDICT_RANK = {'CRITICAL': 0, 'ATTENTION': 1, 'OK': 2, 'NO SSR': 3}


def ssr_verdict(dev):
    """Return (verdict, wan_ports_not_up) using the Option 4 rules.

    CRITICAL  -> the SSR is not reporting connected
    ATTENTION -> connected, but one or more WAN ports are not up
    OK        -> connected and every reported WAN port is up"""
    down = len([p for p in wan_ports(dev) if p[2] != 'UP'])
    if device_status(dev) not in ('CONNECTED', 'ONLINE'):
        return 'CRITICAL', down
    return ('ATTENTION' if down else 'OK'), down


def org_health_sweep(client):
    """Option 9: one health line per site for the whole organization.

    1. Ask for all sites or problem sites only.
    2. Load sites and the merged SSR inventory (org gateway statistics
       carry status and WAN ports, so no per-site request is needed).
    3. One org peer path search and one org alarm search (last
       SWEEP_ALARM_HOURS hours); both are counted per site.
    4. Site VERDICT starts as the worst Option 4 verdict of its SSRs, or
       NO SSR when none is assigned. An OK site becomes ATTENTION when a
       peer path is down or degraded or a critical alarm is open; CRITICAL
       stays reserved for SSRs that are not connected. Sorted worst first,
       then by name. A site is a problem when its verdict is not OK, or
       (NO SSR sites) it still has a peer path or alarm finding."""
    title_block('OPTION 9 | ORG-WIDE HEALTH SWEEP')
    while True:
        mode = input('Show [A]ll sites or [P]roblem sites only, Q=cancel [A]: ').strip().lower()
        if mode in ('', 'a', 'all', 'p', 'problems'):
            break
        if mode in ('q', 'quit'):
            return
        print(' Enter A, P or Q.')
    problems_only = mode.startswith('p')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    print(' Loading peer path statistics and alarms for all sites...')
    paths, paths_cut = client.search(
        '/api/v1/orgs/{}/stats/vpn_peers/search'.format(client.org), {'limit': 1000})
    end = int(time.time())
    start = end - SWEEP_ALARM_HOURS * 3600
    alarms, alarms_cut = client.search('/api/v1/orgs/{}/alarms/search'.format(client.org),
                                       {'start': start, 'end': end, 'limit': 1000})

    # --- Step 3: count peer paths and critical alarms per site -------------
    path_counts = {}
    for path in paths:
        if isinstance(path, dict):
            state = path_state(path)
            if state != 'UP':
                key = (str(path.get('site_id')), state)
                path_counts[key] = path_counts.get(key, 0) + 1
    critical = {}
    for alarm in alarms:
        if (isinstance(alarm, dict) and not alarm.get('acked')
                and str(alarm.get('severity') or '').lower() == 'critical'
                and str(alarm.get('status') or 'open').lower() != 'resolved'):
            critical[str(alarm.get('site_id'))] = critical.get(str(alarm.get('site_id')), 0) + 1

    # --- Step 4: one row per site --------------------------------------------
    rows = []
    for site in ordered:
        sid = str(site['id'])
        routers = by_site.get(sid, [])
        verdicts = [ssr_verdict(d) for d in routers]
        verdict = (min((v for v, _ in verdicts), key=VERDICT_RANK.get) if verdicts else 'NO SSR')
        not_connected = [device_name(d) for d in routers
                         if device_status(d) not in ('CONNECTED', 'ONLINE')]
        wan_down = sum(n for _, n in verdicts)
        down = path_counts.get((sid, 'DOWN'), 0)
        degraded = path_counts.get((sid, 'DEGRADED'), 0)
        alarms_open = critical.get(sid, 0)
        if verdict == 'OK' and (down or degraded or alarms_open):
            verdict = 'ATTENTION'
        reasons = []
        if not_connected:
            reasons.append('{} SSR(s) not connected'.format(len(not_connected)))
        for count, text in ((wan_down, 'WAN port(s) not up'), (down, 'peer path(s) down'),
                            (degraded, 'peer path(s) degraded'),
                            (alarms_open, 'critical alarm(s) open')):
            if count:
                reasons.append('{} {}'.format(count, text))
        rows.append({'site': str(site.get('name') or 'UNNAMED SITE').upper(), 'site_id': sid,
                     'ssrs_connected': len(routers) - len(not_connected),
                     'ssrs_total': len(routers),
                     'wan_ports_down': wan_down, 'paths_down': down,
                     'paths_degraded': degraded, 'critical_alarms': alarms_open,
                     'verdict': verdict, 'reason': '; '.join(reasons),
                     'not_connected': ', '.join(sorted(not_connected, key=str.casefold))})
    rows.sort(key=lambda r: (VERDICT_RANK[r['verdict']], r['site'].casefold(), r['site_id']))
    counts = {}
    for row in rows:
        counts[row['verdict']] = counts.get(row['verdict'], 0) + 1

    def problem(row):
        """True when a site needs attention in the problems-only view."""
        return (row['verdict'] not in ('OK', 'NO SSR') or row['paths_down']
                or row['paths_degraded'] or row['critical_alarms'])
    shown = [r for r in rows if problem(r)] if problems_only else rows

    title_block('ORG-WIDE HEALTH SWEEP | {}'.format(
        'PROBLEM SITES ONLY' if problems_only else 'ALL SITES'),
        'SITES: {}  |  CRITICAL: {}  |  ATTENTION: {}  |  OK: {}  |  NO SSR: {}'.format(
            len(rows), counts.get('CRITICAL', 0), counts.get('ATTENTION', 0),
            counts.get('OK', 0), counts.get('NO SSR', 0)))
    if not rows:
        print(' No sites were returned for this organization.')
    elif not shown:
        print(' No problems found: every site with an SSR is OK, with no peer path down or'
              ' degraded\n and no critical alarm.')
    else:
        print_table([('SITE', 34), ('SSRs', 6), ('WAN DOWN', 8), ('PATHS DOWN/DEG', 14),
                     ('CRIT ALARMS', 11), ('VERDICT', None)],
                    [(r['site'], '{}/{}'.format(r['ssrs_connected'], r['ssrs_total']),
                      r['wan_ports_down'], '{} / {}'.format(r['paths_down'], r['paths_degraded']),
                      r['critical_alarms'], r['verdict']) for r in shown])
    print('\n SSRs = connected / assigned. CRIT ALARMS = unacknowledged critical alarms, last {}h.'
          .format(SWEEP_ALARM_HOURS))
    print(' CRITICAL = an SSR is not connected. ATTENTION = a WAN port is not up, a peer path is')
    print(' down or degraded, or a critical alarm is open. Options 4, 6 and 7 show the detail.')
    if paths_cut or alarms_cut:
        print(' NOTE: Result limit reached; peer path or alarm counts may be incomplete.')
    print('=' * WIDTH)
    print(' Read-only health sweep complete.\n')
    record_result('OPTION 9', 'Org-wide health sweep - {}'.format(
        'problem sites' if problems_only else 'all sites'), shown)


# ============================================================================
# SECTION L3 | OPTION 12: RECENT REBOOTS
# ============================================================================
# Menu option [12]. "Did an SSR restart overnight?": connected SSRs whose
# uptime is shorter than a window (default 24 hours), most recent boot
# first, plus assigned SSRs that are not reporting at all, so a router
# that went down and stayed down is not missed. Uses the org gateway
# statistics only (three org-level requests with sites and inventory).
#   ask_window()     -> window in hours for this option.
#   recent_reboots() -> the interactive option itself.
# ----------------------------------------------------------------------------
REBOOT_WINDOW_DEFAULT_HOURS = 24


def ask_window():
    """Prompt for the Option 12 window; return hours, or None to cancel."""
    prompt = 'Show SSRs up for less than how many hours (1-{}) [{}]: '.format(
        EVENT_WINDOW_MAX_HOURS, REBOOT_WINDOW_DEFAULT_HOURS)
    while True:
        raw = input(prompt).strip().lower()
        if not raw:
            return REBOOT_WINDOW_DEFAULT_HOURS
        if raw in ('q', 'quit'):
            return None
        if raw.isdigit() and 1 <= int(raw) <= EVENT_WINDOW_MAX_HOURS:
            return int(raw)
        print(' Enter a whole number from 1 to {}, or Q to cancel.'.format(EVENT_WINDOW_MAX_HOURS))


def recent_reboots(client):
    """Option 12: SSRs that restarted within a window, and SSRs not reporting.

    1. Ask for the window (Enter = 24 hours, 1 to 168).
    2. Load sites and every gateway with live stats (org level only).
    3. A connected SSR with an uptime below the window is a reboot; BOOTED
       AT is last_seen minus uptime. Missing, zero or invalid uptime is
       UPTIME UNKNOWN and never a reboot. Assigned SSRs that are not
       connected are listed as NOT REPORTING with their last-seen time
       (unassigned spares are left out: they never report)."""
    title_block('OPTION 12 | RECENT REBOOTS')
    hours = ask_window()
    if hours is None:
        return
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    gateways = [d for d in merged_gateways(client) if isinstance(d, dict)]
    site_names = {str(s['id']): str(s.get('name') or 'UNNAMED SITE').upper() for s in ordered}
    now = time.time()
    limit = hours * 3600

    def seconds(epoch):
        """Return a Mist timestamp in seconds (some fields use ms)."""
        value = as_number(epoch)
        return value / 1000.0 if value > 1e11 else value

    rebooted, silent, unknown = [], [], []
    for dev in gateways:
        sid = str(dev.get('site_id') or '')
        last = seconds(dev.get('last_seen'))
        row = {'site': site_names.get(sid, 'SITE ' + sid) if sid else '(UNASSIGNED)',
               'site_id': sid, 'ssr': device_name(dev), 'serial': str(dev.get('serial') or ''),
               'status': device_status(dev), 'firmware': str(dev.get('version') or ''),
               'uptime': '', 'booted_at': '',
               'last_seen': fmt_time(last) if last > 0 else '', 'finding': ''}
        if row['status'] not in ('CONNECTED', 'ONLINE'):
            if sid:
                row['finding'] = 'NOT REPORTING'
                row['sort'] = -last
                row['seen'] = last
                silent.append(row)
            continue
        uptime = as_number(dev.get('uptime'))
        if uptime <= 0:
            row['finding'] = 'UPTIME UNKNOWN'
            unknown.append(row)
            continue
        if uptime < limit:
            booted = (last if last > 0 else now) - uptime
            row.update({'uptime': fmt_duration(uptime), 'booted_at': fmt_time(booted),
                        'finding': 'REBOOTED', 'sort': -booted})
            rebooted.append(row)
    rebooted.sort(key=lambda r: (r['sort'], r['site'].casefold(), r['ssr'].casefold()))
    silent.sort(key=lambda r: (r['sort'], r['site'].casefold(), r['ssr'].casefold()))
    unknown.sort(key=lambda r: (r['site'] == '(UNASSIGNED)', r['site'].casefold(),
                                r['ssr'].casefold()))
    for row in rebooted + silent:
        del row['sort']

    title_block('RECENT REBOOTS | UP LESS THAN {}h'.format(hours),
                'SSRs: {}  |  REBOOTED: {}  |  NOT REPORTING: {}  |  UPTIME UNKNOWN: {}'.format(
                    len(gateways), len(rebooted), len(silent), len(unknown)))
    print('\n REBOOTED IN THE LAST {}h (most recent first)'.format(hours))
    if rebooted:
        print_table([('SITE', 18), ('SSR', 18), ('UPTIME', 11), ('BOOTED AT', 19), ('STATUS', 10),
                     ('FIRMWARE', None)],
                    [(r['site'], r['ssr'], r['uptime'], r['booted_at'], r['status'],
                      r['firmware']) for r in rebooted])
    else:
        print('   None. Every connected SSR has been up for at least {}h.'.format(hours))
    print('\n NOT REPORTING (cannot report uptime; may be down or still booting)')
    if silent:
        print_table([('SITE', 16), ('SSR', 16), ('STATUS', 12), ('FIRMWARE', 14),
                     ('LAST SEEN', None)],
                    [(r['site'], r['ssr'], r['status'], r['firmware'],
                      fmt_time(r['seen'], with_age=True) if r['seen'] > 0 else 'never')
                     for r in silent], wrap=True)
    else:
        print('   None. Every assigned SSR is connected.')
    if unknown:
        print('\n UPTIME UNKNOWN (connected, but Mist reported no uptime): {}'.format(
            ', '.join(r['ssr'] for r in unknown)))
    print('\n BOOTED AT = last seen minus uptime. Unassigned SSRs are listed only if connected.')
    print('=' * WIDTH)
    print(' Times shown in {}. Read-only reboot check complete.\n'.format(local_zone()))
    for row in silent:
        del row['seen']
    record_result('OPTION 12', 'Recent reboots - up less than {}h'.format(hours),
                  rebooted + silent + unknown)


# ============================================================================
# SECTION L4 | OPTION 13: BGP NEIGHBOR STATUS
# ============================================================================
# Menu option [13]. BGP sessions on the SSRs: one site, or ALL sites, from
# GET /orgs/{org}/stats/bgp_peers/search (filtered by site_id for one site;
# 'next' links followed by MistClient.search()). ESTABLISHED is good; any
# other state (idle, connect, active, open_sent, open_config) is a problem,
# and a missing state is shown as UNKNOWN, never as established.
# ----------------------------------------------------------------------------
def bgp_state(peer):
    """Return a BGP neighbor's state in upper case, or UNKNOWN if absent."""
    state = peer.get('state')
    return str(state).strip().upper() if isinstance(state, str) and state.strip() else 'UNKNOWN'


def bgp_neighbor_status(client):
    """Option 13: BGP neighbor state, uptime and routes for a site or org.

    1. Pick a site (number, name, L to list) or ALL, then all neighbors or
       problems only (anything not ESTABLISHED).
    2. Search org BGP peer statistics (site_id filter for one site).
    3. Print one block per site: problem sites first, then by name; within
       a site, not-established first, then by SSR and neighbor."""
    title_block('OPTION 13 | BGP NEIGHBOR STATUS')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    site = pick_site(ordered, by_site, allow_all=True)
    if site is None:
        return
    view = input('Show [A]ll neighbors or [P]roblems only (not established) [A]: ').strip().lower()
    problems_only = view.startswith('p')
    params = {'limit': 1000}
    scope = 'ALL SITES'
    if site != 'ALL':
        params['site_id'] = str(site['id'])
        scope = str(site.get('name') or 'UNNAMED SITE').upper()
    print(' Loading BGP neighbor statistics for {}...'.format(scope))
    peers, truncated = client.search(
        '/api/v1/orgs/{}/stats/bgp_peers/search'.format(client.org), params)

    # --- Step 3: classify, sort and print ------------------------------------
    site_names = {str(s['id']): str(s.get('name') or 'UNNAMED SITE').upper() for s in ordered}
    routers = {norm_mac(d.get('mac')): device_name(d)
               for devs in by_site.values() for d in devs if norm_mac(d.get('mac'))}
    rows = []
    for peer in peers:
        if not isinstance(peer, dict):
            continue
        sid = str(peer.get('site_id') or '')
        mac = norm_mac(peer.get('mac'))
        rows.append({'site': site_names.get(sid, 'SITE ' + sid) if sid else '(NO SITE)',
                     'site_id': sid, 'ssr': routers.get(mac) or str(peer.get('mac') or '-'),
                     'mac': mac, 'neighbor': str(peer.get('neighbor') or '-'),
                     'neighbor_as': display(peer.get('neighbor_as'))
                     if peer.get('neighbor_as') not in (None, '') else '-',
                     'local_as': display(peer.get('local_as'))
                     if peer.get('local_as') not in (None, '') else '-',
                     'state': bgp_state(peer),
                     'uptime': fmt_duration(peer.get('uptime')) if bgp_state(peer) == 'ESTABLISHED'
                     else '-',
                     'rx_routes': fmt_number(peer.get('rx_routes'), digits=0),
                     'tx_routes': fmt_number(peer.get('tx_routes'), digits=0),
                     'vrf': str(peer.get('vrf_name') or '-')})
    bad_sites = {r['site_id'] for r in rows if r['state'] != 'ESTABLISHED'}
    rows.sort(key=lambda r: (r['site_id'] not in bad_sites, r['site'].casefold(), r['site_id'],
                             r['state'] == 'ESTABLISHED', r['ssr'].casefold(), r['neighbor']))
    established = len([r for r in rows if r['state'] == 'ESTABLISHED'])
    unknown = len([r for r in rows if r['state'] == 'UNKNOWN'])
    shown = [r for r in rows if r['state'] != 'ESTABLISHED'] if problems_only else rows

    title_block('BGP NEIGHBORS | {}{}'.format(scope, ' (PROBLEMS ONLY)' if problems_only else ''),
                'NEIGHBORS: {}  |  ESTABLISHED: {}  |  NOT ESTABLISHED: {}  |  UNKNOWN STATE: {}'
                .format(len(rows), established, len(rows) - established - unknown, unknown))
    columns = [('SSR', 16), ('NEIGHBOR', 16), ('REMOTE AS', 10), ('STATE', 11), ('UPTIME', 12),
               ('RX/TX ROUTES', 13), ('VRF', None)]
    if not shown:
        print(' No BGP neighbors reported.' if not rows
              else ' All {} BGP neighbors are ESTABLISHED.'.format(len(rows)))
    seen = []
    for row in shown:
        if row['site_id'] not in seen:
            seen.append(row['site_id'])
    for sid in seen:
        group = [r for r in shown if r['site_id'] == sid]
        print('\n SITE: {}'.format(group[0]['site']))
        print_table(columns, [(r['ssr'], r['neighbor'], r['neighbor_as'], r['state'], r['uptime'],
                               '{} / {}'.format(r['rx_routes'], r['tx_routes']), r['vrf'])
                              for r in group])
    print('\n ESTABLISHED is healthy; any other state is a problem. UNKNOWN = Mist sent no state.')
    if truncated:
        print(' NOTE: Result limit reached; choose a single site for a complete list.')
    print('=' * WIDTH)
    print(' Read-only BGP neighbor check complete.\n')
    record_result('OPTION 13', 'BGP neighbors - {}{}'.format(
        scope, ' - problems only' if problems_only else ''), shown)


# ============================================================================
# SECTION M | OPTION 8: CONFIG DRIFT CHECK (SITE VARIABLES)
# ============================================================================
# Menu option [8]. Compares site variables against a baseline and flags
# anything missing or odd. The baseline is either:
#   [1] a REFERENCE SITE - its variable names become the required list, and
#       values that are IPv4 addresses / CIDR subnets become format rules; or
#   [2] a BASELINE JSON FILE, for example:
#         {
#           "description": "Standard branch SSR variables",
#           "required": {
#             "WAN1_IP":    "ipv4",
#             "LAN_SUBNET": "cidr",
#             "SITE_CODE":  "^[A-Z]{3}[0-9]{2}$",
#             "NTP_SERVER": ""
#           }
#         }
#       Rules: "ipv4", "cidr", "integer", a regular expression, or "" for
#       presence only. "required" may also be a plain list of names.
#
# Findings per site:
#   FAIL  MISSING      required variable not defined at the site
#   FAIL  EMPTY        defined but blank / null
#   FAIL  INVALID      value does not match its format rule
#   WARN  PLACEHOLDER  value such as TBD / CHANGEME or an unresolved {{VAR}}
#   WARN  WHITESPACE   leading or trailing spaces in the value
#   INFO  EXTRA        variable not in the baseline (count and names only)
# ----------------------------------------------------------------------------
def rule_matches(rule, text):
    """Return True when text satisfies a baseline format rule."""
    if not rule:
        return True
    try:
        if rule == 'ipv4':
            ipaddress.IPv4Address(text)
        elif rule == 'cidr':
            if '/' not in text:
                return False
            ipaddress.IPv4Network(text, strict=False)
        elif rule == 'integer':
            int(text)
        else:
            return re.fullmatch(rule, text) is not None
        return True
    except ValueError:
        return False


def infer_rule(value):
    """Derive a format rule from a reference site's value."""
    text = str(value).strip() if isinstance(value, str) else ''
    if rule_matches('ipv4', text):
        return 'ipv4'
    if rule_matches('cidr', text):
        return 'cidr'
    return ''


def load_baseline_file(path):
    """Read and validate a baseline JSON file; return {name: rule}."""
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    required = data.get('required') if isinstance(data, dict) else None
    if isinstance(required, list):
        required = {str(name): '' for name in required}
    if not isinstance(required, dict) or not required:
        raise ValueError('baseline file must contain a non-empty "required" object or list')
    rules = {}
    for name, rule in required.items():
        rule = str(rule or '')
        if rule not in ('', 'ipv4', 'cidr', 'integer'):
            re.compile(rule)   # A bad expression fails here, before the scan.
        rules[str(name)] = rule
    return rules


def check_site(variables, rules):
    """Compare one site's variables to the baseline rules.

    Returns (findings, extras): findings is a list of
    (level, check, variable, shown_value, detail) and extras the sorted names
    of variables that are not in the baseline. Values of sensitive variables
    are checked but always shown masked."""
    findings = []
    for name in sorted(rules, key=str.casefold):
        rule = rules[name]
        if name not in variables:
            findings.append(('FAIL', 'MISSING', name, '-', 'not defined at site'))
            continue
        value = variables[name]
        text = value if isinstance(value, str) else ('' if value is None else display(value))
        shown = mask(name, value)
        if not text.strip():
            findings.append(('FAIL', 'EMPTY', name, shown, 'value is blank'))
            continue
        if rule and not rule_matches(rule, text.strip()):
            findings.append(('FAIL', 'INVALID', name, shown, 'expected {}'.format(rule)))
        if text.strip().upper() in PLACEHOLDER_VALUES or re.search(r'\{\{.*?\}\}', text):
            findings.append(('WARN', 'PLACEHOLDER', name, shown, 'looks unfinished'))
        if text != text.strip():
            findings.append(('WARN', 'WHITESPACE', name, shown, 'extra spaces in value'))
    extras = sorted((str(k) for k in variables if str(k) not in rules), key=str.casefold)
    return findings, extras


def config_drift_check(client):
    """Option 8: flag missing or odd site variables against a baseline.

    1. Choose the baseline: a reference site or a baseline JSON file.
    2. Choose the scope: one site, or ALL sites.
    3. GET each site's settings and run check_site().
    4. Print a summary table (RESULT = FAIL / WARN / PASS per site), then
       the detail for every site that is not PASS."""
    title_block('OPTION 8 | CONFIG DRIFT CHECK - SITE VARIABLES VS BASELINE')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    print('\n Baseline source:')
    print('   [1] Reference site (use a known-good site as the standard)')
    print('   [2] Baseline JSON file')
    source = input('Select baseline [1]: ').strip() or '1'

    # --- Step 1: build the rules -----------------------------------------
    reference = None
    if source == '2':
        path = input('Path to baseline JSON file: ').strip().strip('"')
        try:
            rules = load_baseline_file(path)
        except (OSError, ValueError, re.error) as exc:
            print(' Could not load baseline: {}'.format(exc))
            return
        baseline_label = 'FILE {}'.format(os.path.basename(path))
    elif source == '1':
        print(' Choose the REFERENCE site:')
        reference = pick_site(ordered, by_site)
        if reference is None:
            return
        ref_vars = site_settings(client, reference['id']).get('vars') or {}
        if not isinstance(ref_vars, dict) or not ref_vars:
            print(' The reference site has no site variables to compare against.')
            return
        rules = {str(k): infer_rule(v) for k, v in ref_vars.items()}
        baseline_label = 'REFERENCE SITE {}'.format(str(reference.get('name') or '').upper())
    else:
        print('Invalid selection; returning to menu.')
        return

    # --- Step 2: scope ---------------------------------------------------
    print(' Choose the site(s) to CHECK:')
    scope = pick_site(ordered, by_site, allow_all=True)
    if scope is None:
        return
    targets = ([s for s in ordered if not reference or s['id'] != reference['id']]
               if scope == 'ALL' else [scope])

    # --- Step 3: scan ----------------------------------------------------
    results, errors = [], []
    for index, site in enumerate(targets, 1):
        progress(index, len(targets))
        name = str(site.get('name') or 'UNNAMED SITE').upper()
        try:
            variables = site_settings(client, site['id']).get('vars') or {}
            if not isinstance(variables, dict):
                raise ValueError('Unexpected site variables structure')
        except (RuntimeError, ValueError, requests.RequestException) as exc:
            errors.append('{}: {}'.format(name, exc))
            continue
        findings, extras = check_site(variables, rules)
        levels = {f[0] for f in findings}
        result = 'FAIL' if 'FAIL' in levels else 'WARN' if 'WARN' in levels else 'PASS'
        results.append((site, name, result, findings, extras))
    finish_progress()

    # --- Step 4: report --------------------------------------------------
    counts = {'PASS': 0, 'WARN': 0, 'FAIL': 0}
    for item in results:
        counts[item[2]] += 1
    title_block('CONFIG DRIFT | BASELINE: {} ({} variables)'.format(baseline_label, len(rules)),
                'SITES CHECKED: {}  |  PASS: {}  |  WARN: {}  |  FAIL: {}  |  ERRORS: {}'.format(
                    len(results), counts['PASS'], counts['WARN'], counts['FAIL'], len(errors)))
    print_table([('NO.', 5), ('SITE NAME', 40), ('RESULT', 7), ('FAIL', 5), ('WARN', 5),
                 ('EXTRA', None)],
                [('{:03d}'.format(i), name, result, sum(1 for f in findings if f[0] == 'FAIL'),
                  sum(1 for f in findings if f[0] == 'WARN'), len(extras))
                 for i, (_, name, result, findings, extras) in enumerate(results, 1)])
    for _, name, result, findings, extras in results:
        if result == 'PASS':
            continue
        print('\n' + '-' * WIDTH)
        print(' {} | {}'.format(name, result))
        print('-' * WIDTH)
        print_table([('LEVEL', 5), ('CHECK', 11), ('VARIABLE', 24), ('VALUE', 26),
                     ('DETAIL', None)],
                    findings, indent=3, wrap=True)
        if extras:
            # Variables the baseline does not mention: informational only.
            print('   INFO   EXTRA        {} variable(s) not in baseline:'.format(len(extras)))
            for part in textwrap.wrap(', '.join(extras), WIDTH - 23, break_on_hyphens=False):
                print(' ' * 23 + part)
    if errors:
        print('\n WARNING: {} site(s) could not be checked:'.format(len(errors)))
        for error in errors:
            print('   - {}'.format(error))
    print('=' * WIDTH)
    print(' Read-only drift check complete.\n')
    rows = []
    for site, name, result, findings, extras in results:
        if not findings:
            rows.append({'site': name, 'site_id': site['id'], 'result': result, 'level': '',
                         'check': '', 'variable': '', 'value': '', 'detail': '',
                         'extra_variables': ', '.join(extras)})
        for level, check, variable, shown, detail in findings:
            rows.append({'site': name, 'site_id': site['id'], 'result': result, 'level': level,
                         'check': check, 'variable': variable, 'value': shown, 'detail': detail,
                         'extra_variables': ', '.join(extras)})
    record_result('OPTION 8', 'Config drift - baseline {}'.format(baseline_label), rows)


# ============================================================================
# SECTION M2 | OPTION 10: ORG AUDIT LOG (RECENT CHANGES)
# ============================================================================
# Menu option [10]. "What changed?": the Mist audit log of admin actions
# (who changed what, and when) for the whole org or one site, newest first.
# GET /orgs/{org}/logs is a page/limit list sorted by -timestamp; at most
# AUDIT_MAX_PAGES pages are read so a busy week cannot exhaust the hourly
# API limit.
# Data safety: audit entries carry "before" and "after" copies of the
# changed configuration, which can include secrets. Only the one-line
# message is shown or exported; before/after are never printed or saved.
# ----------------------------------------------------------------------------
AUDIT_PAGE_SIZE = 100            # Option 10: entries per request.
AUDIT_MAX_PAGES = 20             # Option 10: at most 2,000 entries per run.


def org_audit_log(client):
    """Option 10: list recent admin changes from the Mist org audit log.

    1. Pick a time window (default 24 hours, max 7 days), a site (Enter =
       all sites) and an optional text filter.
    2. GET /orgs/{org}/logs with start/end (and site_id for one site),
       newest first, page by page up to AUDIT_MAX_PAGES.
    3. Keep entries whose message, admin or site contains the filter text
       (case-insensitive), and print TIME / ADMIN / SITE / CHANGE."""
    title_block('OPTION 10 | ORG AUDIT LOG (RECENT CHANGES)')
    hours = ask_hours()
    if hours is None:
        return
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    by_site = load_ssr_inventory(client)
    site = pick_site(ordered, by_site, blank_all=True)
    if site is None:
        return
    text = input('Filter text in change, admin or site (Enter=no filter): ').strip()
    end = int(time.time())
    start = end - hours * 3600
    params = {'start': start, 'end': end, 'sort': '-timestamp'}
    scope = 'ALL SITES'
    if site != 'ALL':
        params['site_id'] = str(site['id'])
        scope = str(site.get('name') or 'UNNAMED SITE').upper()
    print(' Reading the audit log for {} (last {}h)...'.format(scope, hours))

    # --- Step 2: page through the audit log --------------------------------
    path = '/api/v1/orgs/{}/logs'.format(client.org)
    entries = []
    truncated = False
    for page in range(1, AUDIT_MAX_PAGES + 1):
        query = dict(params)
        query.update({'page': page, 'limit': AUDIT_PAGE_SIZE})
        payload = client.get(path, query)
        batch = payload.get('results') if isinstance(payload, dict) else None
        if not isinstance(batch, list):
            raise RuntimeError('Unexpected audit log response structure')
        entries.extend(batch)
        total = as_number(payload.get('total'))
        if not batch or len(batch) < AUDIT_PAGE_SIZE or (total and len(entries) >= total):
            break
    else:
        truncated = True

    # --- Step 3: filter, sort and print --------------------------------------
    site_names = {str(s['id']): str(s.get('name') or 'UNNAMED SITE').upper() for s in ordered}

    def site_of(entry):
        """Return the site name for an audit entry, or (ORG)."""
        sid = entry.get('site_id')
        return site_names.get(str(sid), 'SITE ' + str(sid)) if sid else '(ORG)'
    rows = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        row = {'time': fmt_time(entry.get('timestamp')),
               'admin': str(entry.get('admin_name') or '-'), 'site': site_of(entry),
               'site_id': str(entry.get('site_id') or ''),
               'change': ' '.join(str(entry.get('message') or '-').split()),
               'sort': as_number(entry.get('timestamp'))}
        if text and not any(text.casefold() in row[k].casefold()
                            for k in ('change', 'admin', 'site')):
            continue
        rows.append(row)
    rows.sort(key=lambda r: -r['sort'])
    for row in rows:
        del row['sort']
    title_block('ORG AUDIT LOG | {}'.format(scope),
                'WINDOW: last {}h ({} to {})  |  CHANGES: {}{}'.format(
                    hours, fmt_time(start)[5:16], fmt_time(end)[5:16], len(rows),
                    '  |  FILTER: "{}"'.format(clip(text, 20)) if text else ''))
    if rows:
        print_table([('TIME', 19), ('ADMIN', 26), ('SITE', 16), ('CHANGE', None)],
                    [(r['time'], r['admin'], r['site'], r['change']) for r in rows], wrap=True)
    else:
        print(' No changes recorded in this window{}.'.format(
            ' matching the filter' if text else ''))
    if truncated:
        print('\n NOTE: Only the newest {:,} entries were read; shorten the window or pick a site.'
              .format(AUDIT_PAGE_SIZE * AUDIT_MAX_PAGES))
    print('=' * WIDTH)
    print(' Times shown in {}. Configuration before/after values are never shown.'.format(
        local_zone()))
    print(' Read-only audit log check complete.\n')
    record_result('OPTION 10', 'Org audit log - {} - last {}h{}'.format(
        scope, hours, ' - filter "{}"'.format(text) if text else ''), rows)


# ============================================================================
# SECTION M3 | OPTION 11: FIRMWARE COMPLIANCE
# ============================================================================
# Menu option [11]. SSR firmware across the whole org, checked against a
# target: an exact version (default: the most common one) or a minimum
# written as ">=6.3.0". Uses only the org inventory and gateway statistics
# (three org-level requests with sites), never one request per site.
#   version_key()          -> (6, 3, 0, 107, 1) from "6.3.0-107.r1".
#   firmware_compliance()  -> the interactive option itself.
# ----------------------------------------------------------------------------
def version_key(text):
    """Return a firmware version as a tuple of integers for comparison.

    Every run of digits counts, in order, so "6.3.0-107.r1" becomes
    (6, 3, 0, 107, 1) and sorts above "6.2.5-14.r2" (6, 2, 5, 14, 2) and
    above "6.3.0" (6, 3, 0). Returns None when the text holds no digits."""
    numbers = re.findall(r'\d+', str(text or ''))
    return tuple(int(n) for n in numbers) if numbers else None


def firmware_compliance(client):
    """Option 11: SSR firmware versions across the org against a target.

    1. Load sites and every gateway (assigned or not) with live stats.
    2. Ask for the target: an exact version, ">=" plus a minimum version,
       or Enter for the most common reported version.
    3. Each SSR is COMPLIANT (equal to the target, or at least the
       minimum), OLDER, NEWER (exact target only) or UNKNOWN (no version
       reported, never treated as compliant).
    4. Print a summary by version, then the non-compliant SSRs (or every
       SSR on request), sorted by site then SSR name."""
    title_block('OPTION 11 | FIRMWARE COMPLIANCE')
    print(' Loading organization sites and SSR inventory...')
    ordered = load_sites(client)
    gateways = [d for d in merged_gateways(client) if isinstance(d, dict)]
    known = {}
    for dev in gateways:
        if version_key(dev.get('version')):
            name = str(dev.get('version')).strip()
            known[name] = known.get(name, 0) + 1
    common = (max(known, key=lambda v: (known[v], version_key(v))) if known else '')
    if not gateways:
        print(' No SSR was returned for this organization.')
        return
    if not common:
        print(' No SSR reported a firmware version. Enter a target to list them anyway.')
    prompt = 'Target version (exact, or >= for a minimum, e.g. >=6.3.0){}, Q=cancel: '.format(
        ' [{}]'.format(common) if common else '')
    while True:
        raw = input(prompt).strip()
        if raw.lower() in ('q', 'quit') or (not raw and not common):
            return
        if not raw and common:
            print(' Using the most common version in this org: {}'.format(common))
            raw = common
        minimum = raw.startswith('>=')
        target = raw[2:].strip() if minimum else raw
        if version_key(target):
            break
        print(' Enter a version such as 6.3.0-107.r1 or >=6.3.0.')
    show = input('Show [N]on-compliant SSRs only or [A]ll SSRs [N]: ').strip().lower()
    show_all = show.startswith('a')
    goal = version_key(target)

    def result(version):
        """Classify one firmware version against the target."""
        key = version_key(version)
        if not key:
            return 'UNKNOWN'
        if minimum:
            return 'COMPLIANT' if key >= goal else 'OLDER'
        return 'COMPLIANT' if key == goal else 'OLDER' if key < goal else 'NEWER'

    # --- Step 3: one row per SSR ----------------------------------------------
    site_names = {str(s['id']): str(s.get('name') or 'UNNAMED SITE').upper() for s in ordered}
    rows = []
    for dev in gateways:
        version = str(dev.get('version') or '').strip() if version_key(dev.get('version')) else ''
        sid = str(dev.get('site_id') or '')
        rows.append({'site': site_names.get(sid, 'SITE ' + sid) if sid else '(UNASSIGNED)',
                     'site_id': sid, 'ssr': device_name(dev),
                     'serial': str(dev.get('serial') or ''), 'model': str(dev.get('model') or ''),
                     'firmware': version or 'UNKNOWN', 'status': device_status(dev),
                     'result': result(version),
                     'target': ('>= ' if minimum else '') + target})
    rows.sort(key=lambda r: (r['site'] == '(UNASSIGNED)', r['site'].casefold(),
                             r['ssr'].casefold(), r['serial']))
    bad = [r for r in rows if r['result'] != 'COMPLIANT']
    total = len(rows)

    title_block('FIRMWARE COMPLIANCE | TARGET: {}{}'.format('>= ' if minimum else '', target),
                'SSRs: {}  |  COMPLIANT: {}  |  NOT COMPLIANT: {}  |  UNKNOWN VERSION: {}'.format(
                    total, total - len(bad), len([r for r in bad if r['result'] != 'UNKNOWN']),
                    len([r for r in bad if r['result'] == 'UNKNOWN'])))
    by_version = {}
    for row in rows:
        by_version[row['firmware']] = by_version.get(row['firmware'], 0) + 1

    def mark(version):
        """Return the VERSIONS IN USE mark for one version."""
        verdict = result('' if version == 'UNKNOWN' else version)
        if verdict == 'COMPLIANT':
            return 'MEETS MINIMUM' if minimum else 'TARGET'
        return verdict
    print('\n VERSIONS IN USE')
    print_table([('FIRMWARE', 30), ('SSRs', 6), ('SHARE', 7), ('MARK', None)],
                [(v, n, '{:.0f}%'.format(100.0 * n / total), mark(v))
                 for v, n in sorted(by_version.items(),
                                    key=lambda item: (item[0] == 'UNKNOWN',
                                                      [-n for n in (version_key(item[0]) or ())]))])
    listed = rows if show_all else bad
    print('\n {}'.format('ALL SSRs' if show_all else 'SSRs NOT ON THE TARGET'))
    if listed:
        print_table([('SITE', 22), ('SSR', 20), ('MODEL', 9), ('FIRMWARE', 16), ('STATUS', 13),
                     ('RESULT', None)],
                    [(r['site'], r['ssr'], r['model'] or '-', r['firmware'], r['status'],
                      r['result']) for r in listed])
    else:
        print('   Every SSR is on the target firmware.')
    print('\n UNKNOWN = Mist reported no firmware version; such SSRs never count as compliant.')
    print('=' * WIDTH)
    print(' Read-only firmware check complete.\n')
    record_result('OPTION 11', 'Firmware compliance - target {}{}'.format(
        '>= ' if minimum else '', target), listed)


# ============================================================================
# SECTION N | EXPORT LAST RESULT TO CSV OR JSON
# ============================================================================
# Menu option [E]. Saves the most recent report (any option) to a local file
# for attaching to a ticket. This writes to the operator's own disk only; it
# sends nothing to Mist. Existing files are never overwritten.
# ----------------------------------------------------------------------------
def csv_safe(value):
    """Prevent spreadsheet formula injection in CSV cells.

    A cell beginning with = + - @ (or a tab or carriage return, which some
    tools skip before reading a formula) is run as a formula by Excel and
    similar tools. Such text values are prefixed with an apostrophe."""
    text = '' if value is None else str(value)
    if text[:1] in ('=', '+', '-', '@', '\t', '\r') and not re.fullmatch(r'-?\d+(\.\d+)?', text):
        return "'" + text
    return text


def export_last_result(client):
    """Menu [E]: write the last report's rows to a CSV or JSON file.

    The default file name is mist_<option>_<YYYYmmdd-HHMMSS>.<ext> in the
    current working directory. JSON exports include a small header (tool
    version, report title, org ID, capture time, row count). The API token
    is never part of any export."""
    title_block('EXPORT LAST RESULT (CSV / JSON)')
    rows = LAST_RESULT['rows']
    if not LAST_RESULT['captured']:
        print(' Nothing to export yet. Run a report first, then choose E.')
        return
    print(' REPORT   : {}'.format(LAST_RESULT['title']))
    print(' CAPTURED : {}'.format(fmt_time(LAST_RESULT['captured'], with_age=True)))
    print(' ROWS     : {}'.format(len(rows)))
    if not rows:
        print(' The last report had no rows to export.')
        return
    fmt = input('\nFormat: [C]SV or [J]SON, Q=cancel [C]: ').strip().lower() or 'c'
    if fmt in ('q', 'quit'):
        return
    if fmt not in ('c', 'csv', 'j', 'json'):
        print('Invalid format; returning to menu.')
        return
    ext = 'json' if fmt.startswith('j') else 'csv'
    stamp = time.strftime('%Y%m%d-%H%M%S', time.localtime(LAST_RESULT['captured']))
    default = 'mist_{}_{}.{}'.format(LAST_RESULT['option'].lower().replace(' ', ''), stamp, ext)
    path = input('File name [{}]: '.format(default)).strip().strip('"') or default
    columns = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    try:
        # Mode 'x' creates the file and fails if it already exists.
        with open(path, 'x', newline='', encoding='utf-8') as handle:
            if ext == 'csv':
                writer = csv.writer(handle)
                writer.writerow(columns)
                for row in rows:
                    writer.writerow([csv_safe(row.get(c)) for c in columns])
            else:
                json.dump({'tool': 'Juniper Mist SSR NOC Troubleshooting Toolkit',
                           'version': VERSION, 'report': LAST_RESULT['title'],
                           'org_id': client.org,
                           'captured': time.strftime('%Y-%m-%dT%H:%M:%S%z',
                                                     time.localtime(LAST_RESULT['captured'])),
                           'row_count': len(rows), 'rows': rows}, handle, indent=2, default=str)
                handle.write('\n')
    except FileExistsError:
        print(' {} already exists. Choose another name.'.format(path))
        return
    except OSError as exc:
        print(' Could not write file: {}'.format(exc))
        return
    print(' Saved {} row(s) to {}'.format(len(rows), os.path.abspath(path)))
    print(' Review the file before attaching it to a ticket; it may contain internal IPs.\n')


# ============================================================================
# SECTION O | MAIN MENU AND PROGRAM ENTRY POINT
# ============================================================================
# Reads the three environment variables (prompting for any that are
# missing), builds one MistClient, and loops on the main menu until Q.
# The menu is defined once in MENU so the screen and the dispatch can
# never disagree. To add an option: write the function (it receives the
# MistClient), then add one (key, label, function) line to MENU.
# ----------------------------------------------------------------------------
MENU = (
    ('SITE VARIABLES AND NETWORKS', (
        ('1', 'Site Variable Lookup / Reverse IPv4 Lookup', variable_lookup),
        ('2', 'List All Site Variables by Site', list_all_site_variables),
        ('3', 'WAN Network Lookup by IPv4 Subnet', network_lookup))),
    ('SSR HEALTH AND STATUS', (
        ('4', 'SSR Health Snapshot by Site', ssr_health_snapshot),
        ('5', 'Device Lookup (Serial / MAC / Hostname)', device_lookup),
        ('6', 'Alarms and Recent Events', alarms_and_events),
        ('7', 'WAN Peer Path Status', peer_path_status),
        ('9', 'Org-Wide Health Sweep', org_health_sweep),
        ('12', 'Recent Reboots', recent_reboots),
        ('13', 'BGP Neighbor Status', bgp_neighbor_status))),
    ('COMPLIANCE AND REPORTING', (
        ('8', 'Config Drift Check (Site Variables)', config_drift_check),
        ('10', 'Org Audit Log (Recent Changes)', org_audit_log),
        ('11', 'Firmware Compliance', firmware_compliance),
        ('E', 'Export Last Result (CSV / JSON)', export_last_result))),
)

# Options that print the API CALLS footer (see print_api_calls()).
COUNTED_OPTIONS = (ssr_health_snapshot, device_lookup, alarms_and_events, peer_path_status,
                   config_drift_check, org_health_sweep, org_audit_log, firmware_compliance,
                   recent_reboots, bgp_neighbor_status)


def print_main_menu():
    """Render the grouped main menu, noting any report ready to export."""
    width = 64
    print('\n' + '=' * width)
    print(' JUNIPER MIST SSR - NOC TROUBLESHOOTING TOOLKIT v{}'.format(VERSION))
    print(' READ-ONLY / HTTPS GET ONLY')
    print('=' * width)
    for group, items in MENU:
        print(' ' + group)
        for key, label, _ in items:
            extra = ''
            if key == 'E' and LAST_RESULT['rows']:
                extra = '  ({} row(s) ready)'.format(len(LAST_RESULT['rows']))
            print('   [{}] {}{}'.format(key, label, extra))
    print('-' * width)
    print('   [Q] Quit')


# Mist allows 5,000 API calls per hour per organization by default. Options
# 4 to 13 report how many calls they used, and warn above API_CALL_WARN (20%
# of that hour) so an operator can space out large org-wide scans. Options 1
# to 3 keep their established output unchanged.
MIST_HOURLY_LIMIT = 5000
API_CALL_WARN = 1000


def print_api_calls(count):
    """Print the API call footer after options 4 to 13."""
    print(' API CALLS: {}'.format(count))
    if count >= API_CALL_WARN:
        print(' NOTE: this run used about {}% of the Mist limit of {:,} calls per hour.'.format(
            int(round(100.0 * count / MIST_HOURLY_LIMIT)), MIST_HOURLY_LIMIT))


def main():
    """Initialize credentials and run the interactive NOC menu.

    Read Mist host/org/token from environment variables when available,
    otherwise prompt for missing values (hide the token with getpass).
    Construct one MistClient and dispatch the chosen option. Catch
    expected API/input failures per option, pause for review, and return
    to the menu without modifying device or organization configuration."""
    safe_console()
    print('JUNIPER MIST SSR - NOC TROUBLESHOOTING v{}'.format(VERSION))
    print('READ-ONLY: HTTPS GET requests only. No configuration changes.\n')
    # --- Credentials: environment first, interactive prompt second -----
    # MIST_HOST      optional, defaults to the Global 01 cloud
    # MIST_ORG_ID    prompted for if unset
    # MIST_API_TOKEN prompted for if unset (hidden input via getpass)
    host = os.environ.get('MIST_HOST', 'https://api.mist.com').strip()
    org = os.environ.get('MIST_ORG_ID', '').strip() or input('Mist Organization ID: ').strip()
    token = (os.environ.get('MIST_API_TOKEN', '').strip()
             or getpass.getpass('Mist API Token (hidden): ').strip())
    if not org or not token:
        sys.exit('Organization ID and API token are required.')
    try:
        client = MistClient(host, org, token)
    except ValueError as exc:
        sys.exit(str(exc))
    handlers = {key.lower(): func for _, items in MENU for key, _, func in items}
    # One shared API client is reused across successive menu selections.
    while True:
        print_main_menu()
        choice = input('\nSelection: ').strip().lower()
        if choice == 'q':
            print('Goodbye.')
            break
        handler = handlers.get(choice)
        if handler is None:
            print('Invalid selection.')
            continue
        # Each option runs inside its own try/except so an API error prints
        # a message and returns to this menu instead of ending the program.
        calls_before = client.calls
        try:
            handler(client)
        except (RuntimeError, ValueError, requests.RequestException) as exc:
            print('\nERROR: {}'.format(exc))
        except Exception as exc:
            # Safety net: data Mist was not expected to send must never end
            # the session with a traceback. Nothing was changed in Mist.
            print('\nERROR: Unexpected data from the Mist API ({}: {}). '
                  'Please report this with the option used.'.format(type(exc).__name__, exc))
        if handler in COUNTED_OPTIONS:
            print_api_calls(client.calls - calls_before)
        input('Press Enter to return to menu...')


# Run the menu when executed directly; Ctrl+C exits cleanly.
if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nCancelled.')
