# Changelog

All notable changes to the Juniper Mist SSR Troubleshooting Toolkit are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the
`VERSION` constant in the script.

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
