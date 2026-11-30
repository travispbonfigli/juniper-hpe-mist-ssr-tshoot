"""Regression tests for the Mist SSR NOC toolkit, run against a mocked API.

Usage: python3 tests/test_toolkit.py template_ops_mist_ssr_tshoot_v3.0.py [<previous_release.py>]
No network access is used; every HTTP GET is answered by mockmist.MockMist.
"""
import builtins
import contextlib
import csv
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import time
import unittest
from unittest import mock

import requests
import mockmist as M

NEW = os.path.abspath(sys.argv[1])
OLD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
SAMPLES = os.environ.get('SAMPLE_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
os.environ['TZ'] = 'UTC'
time.tzset()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def forbidden(*a, **k):
    raise AssertionError('non-GET HTTP method used')


def run(mod, func, inputs, api=None):
    """Run one option with scripted input; return (stdout, api)."""
    api = api or M.MockMist()
    feed = iter(inputs)

    def fake_input(prompt=''):
        value = next(feed)
        sys.stdout.write(prompt + value + '\n')
        return value
    out = io.StringIO()
    with mock.patch.object(requests.Session, 'get', lambda s, url, **kw: api(s, url, **kw)), \
            mock.patch.object(requests.Session, 'post', forbidden), \
            mock.patch.object(requests.Session, 'put', forbidden), \
            mock.patch.object(requests.Session, 'patch', forbidden), \
            mock.patch.object(requests.Session, 'delete', forbidden), \
            mock.patch.object(builtins, 'input', fake_input), \
            mock.patch.object(mod.time, 'time', lambda: M.NOW), \
            mock.patch.object(mod.time, 'sleep', lambda s: None), \
            contextlib.redirect_stdout(out):
        client = mod.MistClient('https://api.mist.com', M.ORG, M.TOKEN)
        getattr(mod, func)(client)
    text = out.getvalue()
    assert M.TOKEN not in text, 'token leaked to output'
    assert all(c[0] == 'GET' for c in api.calls)
    return text, api


def save(name, text):
    if not name.startswith('opt1') and not name.startswith('opt2') and not name.startswith('opt3'):
        # Temp-file paths echoed by the tool can be long on macOS; they are
        # operator input, not report layout, so they are exempt.
        tmp = (tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir()))
        wide = [l for l in text.splitlines() if len(l) > 100 and not any(t in l for t in tmp)]
        assert not wide, 'line over 100 chars in {}: {!r}'.format(name, wide[0])
    os.makedirs(SAMPLES, exist_ok=True)
    with open(os.path.join(SAMPLES, name + '.txt'), 'w') as fh:
        fh.write(text)


NEW_MOD = load(NEW, 'toolkit_new')
OLD_MOD = load(OLD, 'toolkit_old') if OLD else None

# Scenarios for options 1-3, shared by the v2.0 vs v3.0 comparison.
LEGACY = [
    ('opt1_name', 'variable_lookup', ['LOCAL_WEB_SERVER'], {}),
    ('opt1_braces', 'variable_lookup', ['{{SITE_CODE}}'], {}),
    ('opt1_case', 'variable_lookup', ['local_web_server'], {}),
    ('opt1_ip', 'variable_lookup', ['10.0.0.53'], {}),
    ('opt1_ip_secret_skipped', 'variable_lookup', ['10.20.1.1'], {}),
    ('opt1_bad_ip', 'variable_lookup', ['10.20.1'], {}),
    ('opt1_ipv6', 'variable_lookup', ['2001:db8::1'], {}),
    ('opt1_blank', 'variable_lookup', [''], {}),
    ('opt1_site_error', 'variable_lookup', ['LAN_SUBNET'], {'fail_settings': {M.S_DAL: 403}}),
    ('opt1_retry', 'variable_lookup', ['SITE_CODE'], {'flaky': {'/api/v1/sites/{}/setting'.format(M.S_HQ): 2}}),
    ('opt2_all', 'list_all_site_variables', ['0'], {}),
    ('opt2_connected', 'list_all_site_variables', ['a'], {}),
    ('opt2_one', 'list_all_site_variables', ['xyz', '99', '1'], {}),
    ('opt2_cancel', 'list_all_site_variables', ['q'], {}),
    ('opt3_match', 'network_lookup', ['10.20.1.0/24'], {}),
    ('opt3_template', 'network_lookup', ['172.31.10.0/24'], {}),
    ('opt3_device_cfg', 'network_lookup', ['10.0.0.0/22'], {}),
    ('opt3_nomatch', 'network_lookup', ['10.99.0.0/16'], {}),
    ('opt3_hostbits', 'network_lookup', ['10.20.1.5/24'], {}),
]


def without_notices(text):
    """Remove retry notice lines, which appear only when a request is retried."""
    return ''.join(l for l in text.splitlines(True)
                   if not re.match(r' (Mist rate limit hit|Mist server error \d+|Connection to Mist lost)', l))


class Legacy(unittest.TestCase):
    """Options 1-3 must produce byte-identical output to the previous release."""

    def test_identical_to_previous(self):
        if not OLD_MOD:
            self.skipTest('no previous version given')
        for name, func, inputs, kw in LEGACY:
            with self.subTest(name):
                new, api_new = run(NEW_MOD, func, inputs, M.MockMist(**kw))
                old, api_old = run(OLD_MOD, func, inputs, M.MockMist(**kw))
                # Retry notices (3.0.3) appear only when Mist misbehaves; the
                # report itself must not change.
                self.assertEqual(without_notices(new), without_notices(old))
                if 'flaky' not in kw:
                    self.assertEqual(new, old)
                self.assertEqual(api_new.calls, api_old.calls)
                save(name, new)

    def test_expected_content(self):
        flaky = {'flaky': {'/api/v1/sites/{}/setting'.format(M.S_HQ): 2}}
        out, _ = run(NEW_MOD, 'variable_lookup', ['SITE_CODE'], M.MockMist(**flaky))
        self.assertEqual(out.count(' Mist server error 503, waiting'), 2)
        self.assertIn(' Mist server error 503, waiting 2s (retry 2 of 3) ...', out)
        out, _ = run(NEW_MOD, 'variable_lookup', ['LOCAL_WEB_SERVER'])
        self.assertIn('MATCHES: 4 | SITES CHECKED: 5/5', out)
        out, _ = run(NEW_MOD, 'variable_lookup', ['10.20.1.1'])
        self.assertNotIn('not-a-real-secret', out)
        out, _ = run(NEW_MOD, 'list_all_site_variables', ['0'])
        self.assertIn('[MASKED - SENSITIVE]', out)
        self.assertNotIn('not-a-real-secret', out)
        out, _ = run(NEW_MOD, 'network_lookup', ['10.20.1.0/24'])
        self.assertIn('ATL-POS | ADDRESSES: 10.20.1.64/27', out)
        self.assertIn('EVIDENCE : DIRECT NETWORK SITE ID', out)
        out, _ = run(NEW_MOD, 'network_lookup', ['10.0.0.0/22'])
        self.assertIn('SITE SSR GATEWAY CONFIGURATION', out)


class Health(unittest.TestCase):
    def test_multi_ssr_site(self):
        out, api = run(NEW_MOD, 'ssr_health_snapshot', ['hq'])
        save('opt4_hq', out)
        self.assertIn('SSR HEALTH SNAPSHOT | HQ-DATACENTER', out)
        self.assertIn('ATTENTION - 1 WAN port(s) not up: ge-0/0/2', out)
        self.assertIn('OK - connected, all WAN ports up', out)
        self.assertIn('106d 12h 00m', out)
        self.assertIn('29% / 62%', out)
        self.assertIn('/api/v1/sites/{}/stats/devices'.format(M.S_HQ), [c[1] for c in api.calls])

    def test_down_site_and_picker(self):
        out, _ = run(NEW_MOD, 'ssr_health_snapshot', ['branch', 'nowhere', '3'])
        save('opt4_dal', out)
        self.assertIn('4 sites match "branch"', out)
        self.assertIn('No site name contains "nowhere"', out)
        self.assertIn('CRITICAL - SSR is not reporting connected', out)

    def test_no_ssr_and_cancel(self):
        out, _ = run(NEW_MOD, 'ssr_health_snapshot', ['PHX-Branch-03'])
        self.assertIn('No SSR is assigned to this site', out)
        out, _ = run(NEW_MOD, 'ssr_health_snapshot', ['q'])
        self.assertNotIn('SNAPSHOT |', out)

    def test_unknown_status(self):
        out, _ = run(NEW_MOD, 'ssr_health_snapshot', ['den'])
        self.assertIn('STATUS : UNKNOWN', out)
        self.assertIn('WAN PORTS  : NONE REPORTED', out)


class DeviceLookup(unittest.TestCase):
    def test_serial_mac_name(self):
        out, _ = run(NEW_MOD, 'device_lookup', ['tx1022af0003'])
        save('opt5_serial', out)
        self.assertIn('MATCHES: 1 (EXACT)', out)
        for mac in ('90:EC:77:00:00:02', '90-ec-77-00-00-02', '90ec.7700.0002'):
            out, _ = run(NEW_MOD, 'device_lookup', [mac])
            self.assertIn('DAL-BR02-SSR1', out)
            self.assertIn('BRANCH-SSR-STANDARD ({})'.format(M.TPL), out)
        out, _ = run(NEW_MOD, 'device_lookup', ['HQ-DC'])
        save('opt5_partial', out)
        self.assertIn('MATCHES: 2 (PARTIAL)', out)

    def test_unassigned_and_none(self):
        out, _ = run(NEW_MOD, 'device_lookup', ['TX1022AF0009'])
        self.assertIn('NOT ASSIGNED TO A SITE', out)
        out, _ = run(NEW_MOD, 'device_lookup', ['ZZZ'])
        self.assertIn('No SSR in this organization matches', out)


class AlarmsEvents(unittest.TestCase):
    def test_site_all_ssrs(self):
        out, api = run(NEW_MOD, 'alarms_and_events', ['hq', '', ''])
        save('opt6_hq', out)
        self.assertIn('ACTIVE ALARMS: 2', out)
        self.assertIn('(1 acknowledged alarm(s) in this window not listed.)', out)
        # critical sorts before major
        self.assertLess(out.index('gateway_peer_path_down'), out.index('gateway_wan_port_down'))
        self.assertIn('GW_ARP_RESOLVED', out)
        # search pagination followed 'next' links
        self.assertTrue(any('search_after' in c[2] for c in api.calls))

    def test_one_ssr_short_window(self):
        out, api = run(NEW_MOD, 'alarms_and_events', ['hq', '2', 'abc', '1'])
        self.assertIn('HQ-DC-SSR-B', out)
        self.assertIn('None in this window.', out)
        self.assertIn('Enter a whole number from 1 to 168', out)
        self.assertTrue(any(c[2].get('mac') == '90ec77000004' for c in api.calls))


class PeerPaths(unittest.TestCase):
    def test_site(self):
        out, _ = run(NEW_MOD, 'peer_path_status', ['hq'])
        save('opt7_hq', out)
        self.assertIn('PATHS: 4  |  UP: 2  |  DEGRADED: 1  |  DOWN: 1', out)
        lines = [l for l in out.splitlines() if 'HQ-DC-SSR-A' in l and 'ge-0/0/' in l]
        self.assertTrue(lines[0].split()[4] == 'DOWN')

    def test_org_wide(self):
        out, _ = run(NEW_MOD, 'peer_path_status', ['ALL'])
        save('opt7_all', out)
        self.assertIn('SITE: DAL-BRANCH-02', out)
        self.assertNotIn('  UP  ', out)

    def test_foreign_next_link_refused(self):
        client = NEW_MOD.MistClient('https://api.mist.com', M.ORG, M.TOKEN)
        with mock.patch.object(client, 'get', side_effect=[
                {'results': [1], 'next': 'https://evil.example.com/api/v1/x'}]):
            with self.assertRaises(RuntimeError):
                client.search('/api/v1/x')
        with mock.patch.object(client, 'get', side_effect=[
                {'results': [1], 'next': 'https://api.mist.com/api/v1/x?search_after=1'}, {'results': [2]}]):
            self.assertEqual(client.search('/api/v1/x'), ([1, 2], False))


class HealthSweep(unittest.TestCase):
    def test_all_sites(self):
        out, api = run(NEW_MOD, 'org_health_sweep', ['a'])
        save('opt9_all', out)
        self.assertIn('SITES: 5  |  CRITICAL: 2  |  ATTENTION: 2  |  OK: 0  |  NO SSR: 1', out)
        names = ('DAL-BRANCH-02', 'DEN-BRANCH-04', 'HQ-DATACENTER', 'ATL-BRANCH-01', 'PHX-BRANCH-03')
        lines = [l.split() for l in out.splitlines() if l.split()[:1] and l.split()[0] in names]
        self.assertEqual([l[0] for l in lines], ['DAL-BRANCH-02', 'DEN-BRANCH-04', 'ATL-BRANCH-01',
                                                 'HQ-DATACENTER', 'PHX-BRANCH-03'])
        atl = [l for l in lines if l[0] == 'ATL-BRANCH-01'][0]
        self.assertEqual(atl[-1], 'ATTENTION')     # all ports up, but a degraded peer path
        rows = {r['site']: r for r in NEW_MOD.LAST_RESULT['rows']}
        self.assertEqual(rows['ATL-BRANCH-01']['reason'], '1 peer path(s) degraded')
        self.assertEqual(rows['DAL-BRANCH-02']['reason'],
                         '1 SSR(s) not connected; 2 WAN port(s) not up; 1 peer path(s) down')
        self.assertEqual(rows['PHX-BRANCH-03']['reason'], '')
        hq = [l for l in lines if l[0] == 'HQ-DATACENTER'][0]
        self.assertEqual(hq[1:], ['2/2', '1', '1', '/', '1', '1', 'ATTENTION'])
        # Org-level requests only: never a per-site call.
        paths = {c[1] for c in api.calls}
        self.assertFalse([p for p in paths if p.startswith('/api/v1/sites/')])
        self.assertEqual(paths, {'/api/v1/orgs/{}/{}'.format(M.ORG, p) for p in (
            'sites', 'inventory', 'stats/devices', 'stats/vpn_peers/search', 'alarms/search')})
        alarm_call = [c for c in api.calls if c[1].endswith('/alarms/search')][0]
        self.assertEqual(int(alarm_call[2]['end']) - int(alarm_call[2]['start']), 24 * 3600)
        self.assertEqual(NEW_MOD.LAST_RESULT['option'], 'OPTION 9')
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 5)

    def test_problems_only_and_cancel(self):
        out, _ = run(NEW_MOD, 'org_health_sweep', ['x', 'p'])
        save('opt9_problems', out)
        self.assertIn('Enter A, P or Q.', out)
        self.assertIn('PROBLEM SITES ONLY', out)
        self.assertIn('ATL-BRANCH-01', out)        # degraded peer path -> ATTENTION
        self.assertNotIn('PHX-BRANCH-03', out)     # no SSR, nothing wrong
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 4)
        out, api = run(NEW_MOD, 'org_health_sweep', ['q'])
        self.assertNotIn('HEALTH SWEEP |', out)
        self.assertEqual(api.calls, [])

    def test_clean_org(self):
        class Healthy(M.MockMist):
            def __call__(self, session, url, params=None, **kw):
                resp = M.MockMist.__call__(self, session, url, params=params, **kw)
                data = resp.json()
                if url.endswith('/stats/devices'):
                    for d in data:
                        d['status'] = 'connected'
                        d['if_stat'] = {}
                if url.endswith(('/vpn_peers/search', '/alarms/search')):
                    data.pop('next', None)
                    data['results'] = []
                return M.Resp(resp.status_code, data)
        out, _ = run(NEW_MOD, 'org_health_sweep', ['p'], Healthy())
        self.assertIn('No problems found', out)
        self.assertIn('CRITICAL: 0  |  ATTENTION: 0  |  OK: 4  |  NO SSR: 1', out)

    def test_acked_resolved_and_minor_alarms_not_counted(self):
        alarms = {M.S_ATL: [
            {'id': 'x1', 'type': 't', 'severity': 'critical', 'count': 1, 'acked': True,
             'timestamp': M.NOW - 60, 'last_seen': M.NOW - 60},
            {'id': 'x2', 'type': 't', 'severity': 'critical', 'count': 1, 'acked': False,
             'status': 'resolved', 'timestamp': M.NOW - 60, 'last_seen': M.NOW - 60},
            {'id': 'x3', 'type': 't', 'severity': 'major', 'count': 1, 'acked': False,
             'timestamp': M.NOW - 60, 'last_seen': M.NOW - 60},
            {'id': 'x4', 'type': 't', 'severity': 'CRITICAL', 'count': 1, 'acked': False,
             'status': 'open', 'timestamp': M.NOW - 60, 'last_seen': M.NOW - 60}]}
        with mock.patch.object(M, 'ALARMS', alarms):
            run(NEW_MOD, 'org_health_sweep', ['a'])
        atl = [r for r in NEW_MOD.LAST_RESULT['rows'] if r['site'] == 'ATL-BRANCH-01'][0]
        self.assertEqual(atl['critical_alarms'], 1)

    def test_alarm_alone_flags_attention_not_critical(self):
        class NoPaths(M.MockMist):
            def __call__(self, session, url, params=None, **kw):
                resp = M.MockMist.__call__(self, session, url, params=params, **kw)
                data = resp.json()
                if url.endswith('/vpn_peers/search'):
                    data.pop('next', None)
                    data['results'] = []
                return M.Resp(resp.status_code, data)
        alarms = {M.S_ATL: [{'id': 'c1', 'type': 't', 'severity': 'critical', 'count': 1,
                             'acked': False, 'timestamp': M.NOW - 60, 'last_seen': M.NOW - 60}]}
        with mock.patch.object(M, 'ALARMS', alarms):
            run(NEW_MOD, 'org_health_sweep', ['a'], NoPaths())
        rows = {r['site']: r for r in NEW_MOD.LAST_RESULT['rows']}
        self.assertEqual(rows['ATL-BRANCH-01']['verdict'], 'ATTENTION')
        self.assertEqual(rows['ATL-BRANCH-01']['reason'], '1 critical alarm(s) open')
        self.assertEqual(rows['PHX-BRANCH-03']['verdict'], 'NO SSR')


class AuditLog(unittest.TestCase):
    def logs_calls(self, api):
        return [c for c in api.calls if c[1] == '/api/v1/orgs/{}/logs'.format(M.ORG)]

    def test_all_sites_newest_first(self):
        out, api = run(NEW_MOD, 'org_audit_log', ['', '', ''])
        save('opt10_all', out)
        self.assertIn('ORG AUDIT LOG | ALL SITES', out)
        self.assertIn('WINDOW: last 24h (11-28 13:00 to 11-29 13:00)  |  CHANGES: 4', out)
        order = [out.index(t) for t in ('RADIUS_SECRET', 'Assigned device', 'BRANCH-SSR-STANDARD',
                                        'firmware')]
        self.assertEqual(order, sorted(order))
        self.assertIn('(ORG)', out)
        self.assertNotIn('ATL-CORP-LAN', out)        # older than 24 hours
        (call,) = self.logs_calls(api)
        q = call[2]
        self.assertEqual((q['sort'], q['page'], int(q['end']) - int(q['start'])),
                         ('-timestamp', '1', 24 * 3600))
        self.assertNotIn('site_id', q)
        self.assertEqual(NEW_MOD.LAST_RESULT['option'], 'OPTION 10')
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 4)

    def test_before_after_never_shown_or_exported(self):
        out, _ = run(NEW_MOD, 'org_audit_log', ['168', '', ''])
        self.assertNotIn('not-a-real-secret', out)
        self.assertNotIn('198.51.100.7', out)        # source IP is not shown
        dump = json.dumps(NEW_MOD.LAST_RESULT['rows'])
        self.assertNotIn('not-a-real-secret', dump)
        self.assertEqual(set(NEW_MOD.LAST_RESULT['rows'][0]),
                         {'time', 'admin', 'site', 'site_id', 'change'})

    def test_site_and_text_filters(self):
        out, api = run(NEW_MOD, 'org_audit_log', ['168', 'hq', 'FIRMWARE'])
        save('opt10_site_filter', out)
        self.assertIn('ORG AUDIT LOG | HQ-DATACENTER', out)
        self.assertIn('CHANGES: 1  |  FILTER: "FIRMWARE"', out)
        self.assertEqual(self.logs_calls(api)[0][2]['site_id'], M.S_HQ)
        run(NEW_MOD, 'org_audit_log', ['168', '', 'sam sample'])
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 2)
        run(NEW_MOD, 'org_audit_log', ['168', '', 'dal-branch-02'])   # site name matches too
        self.assertEqual([r['admin'] for r in NEW_MOD.LAST_RESULT['rows']], ['Sam Sample'])
        out, _ = run(NEW_MOD, 'org_audit_log', ['', '', 'zzz'])
        self.assertIn('No changes recorded in this window matching the filter.', out)

    def test_pagination_and_page_limit(self):
        with mock.patch.object(NEW_MOD, 'AUDIT_PAGE_SIZE', 2):
            out, api = run(NEW_MOD, 'org_audit_log', ['168', '', ''])
            self.assertEqual([c[2]['page'] for c in self.logs_calls(api)], ['1', '2', '3'])
            self.assertIn('CHANGES: 5', out)
            self.assertNotIn('NOTE: Only the newest', out)
            with mock.patch.object(NEW_MOD, 'AUDIT_MAX_PAGES', 2):
                out, api = run(NEW_MOD, 'org_audit_log', ['168', '', ''])
            self.assertEqual(len(self.logs_calls(api)), 2)
            self.assertIn('CHANGES: 4', out)
            self.assertIn('NOTE: Only the newest 4 entries were read', out)

    def test_cancel(self):
        out, api = run(NEW_MOD, 'org_audit_log', ['q'])
        self.assertEqual(api.calls, [])
        out, api = run(NEW_MOD, 'org_audit_log', ['', 'q'])
        self.assertNotIn('ORG AUDIT LOG |', out)
        self.assertEqual(self.logs_calls(api), [])


class Firmware(unittest.TestCase):
    def table(self, out, heading):
        part = out.split(heading, 1)[1].split('\n\n', 1)[0]
        return [l.split() for l in part.splitlines()[3:] if l.strip()]

    def test_version_key(self):
        k = NEW_MOD.version_key
        self.assertEqual(k('6.3.0-107.r1'), (6, 3, 0, 107, 1))
        self.assertGreater(k('6.3.0-107.r1'), k('6.2.5-14.r2'))
        self.assertGreater(k('6.2.10-1.r1'), k('6.2.9-99.r9'))   # numbers, not strings
        self.assertGreater(k('6.3.0-107.r1'), k('6.3.0'))
        self.assertGreater(k('6.3.0-14.r2'), k('6.3.0-9.r2'))
        for bad in ('', None, 'n/a', {}, []):
            self.assertIsNone(k(bad))

    def test_default_most_common(self):
        out, api = run(NEW_MOD, 'firmware_compliance', ['', ''])
        save('opt11_default', out)
        self.assertIn('[6.3.0-107.r1]', out)
        self.assertIn('Using the most common version in this org: 6.3.0-107.r1', out)
        self.assertIn('SSRs: 6  |  COMPLIANT: 3  |  NOT COMPLIANT: 2  |  UNKNOWN VERSION: 1', out)
        self.assertEqual(self.table(out, 'VERSIONS IN USE'),
                         [['6.3.0-107.r1', '3', '50%', 'TARGET'], ['6.2.5-5.r2', '2', '33%', 'OLDER'],
                          ['UNKNOWN', '1', '17%', 'UNKNOWN']])
        listed = self.table(out, 'SSRs NOT ON THE TARGET')
        self.assertEqual([l[0] for l in listed], ['DAL-BRANCH-02', 'DEN-BRANCH-04', '(UNASSIGNED)'])
        self.assertEqual(listed[-1][-1], 'UNKNOWN')          # no version is never compliant
        self.assertFalse([c for c in api.calls if c[1].startswith('/api/v1/sites/')])
        self.assertEqual(len(api.calls), 3)
        self.assertEqual(NEW_MOD.LAST_RESULT['option'], 'OPTION 11')
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 3)

    def test_minimum_and_all(self):
        out, _ = run(NEW_MOD, 'firmware_compliance', ['>=6.2.5', 'a'])
        save('opt11_minimum_all', out)
        self.assertIn('TARGET: >= 6.2.5', out)
        self.assertIn('COMPLIANT: 5  |  NOT COMPLIANT: 0  |  UNKNOWN VERSION: 1', out)
        self.assertEqual(len(self.table(out, 'ALL SSRs')), 6)
        self.assertEqual([r['result'] for r in NEW_MOD.LAST_RESULT['rows']].count('COMPLIANT'), 5)
        out, _ = run(NEW_MOD, 'firmware_compliance', ['>= 6.3', ''])
        self.assertIn('COMPLIANT: 3  |  NOT COMPLIANT: 2', out)

    def test_exact_newer_and_bad_input(self):
        out, _ = run(NEW_MOD, 'firmware_compliance', ['latest', '6.2.5-5.r2', ''])
        self.assertIn('Enter a version such as 6.3.0-107.r1 or >=6.3.0.', out)
        self.assertEqual(self.table(out, 'VERSIONS IN USE')[0][-1], 'NEWER')
        self.assertIn('COMPLIANT: 2  |  NOT COMPLIANT: 3', out)
        out, api = run(NEW_MOD, 'firmware_compliance', ['q'])
        self.assertNotIn('TARGET:', out)

    def test_no_versions_reported(self):
        class NoVersions(M.MockMist):
            def __call__(self, session, url, params=None, **kw):
                resp = M.MockMist.__call__(self, session, url, params=params, **kw)
                data = resp.json()
                if url.endswith('/stats/devices'):
                    for d in data:
                        d.pop('version', None)
                return M.Resp(resp.status_code, data)
        out, _ = run(NEW_MOD, 'firmware_compliance', [''], NoVersions())
        self.assertIn('No SSR reported a firmware version.', out)
        self.assertNotIn('TARGET:', out)                     # Enter cancels: no default
        out, _ = run(NEW_MOD, 'firmware_compliance', ['6.3.0', ''], NoVersions())
        self.assertNotIn('Using the most common', out)
        self.assertIn('COMPLIANT: 0  |  NOT COMPLIANT: 0  |  UNKNOWN VERSION: 6', out)


class Reboots(unittest.TestCase):
    class Patched(M.MockMist):
        """Mock whose gateway stats are overridden per MAC: {mac: {field: value}}."""
        def __init__(self, changes):
            M.MockMist.__init__(self)
            self.changes = changes

        def __call__(self, session, url, params=None, **kw):
            resp = M.MockMist.__call__(self, session, url, params=params, **kw)
            data = resp.json()
            if url.endswith('/orgs/{}/stats/devices'.format(M.ORG)):
                for d in data:
                    d.update(self.changes.get(d.get('mac'), {}))
                extra = self.changes.get('extra')
                if extra and int(params.get('page', 1)) == 1:
                    data.append(dict(extra))
            return M.Resp(resp.status_code, data)

    def section(self, out, heading):
        part = out.split(heading, 1)[1].split('\n\n', 1)[0]
        return [l.split() for l in part.splitlines()[3:] if l.strip()]

    def test_default_window(self):
        out, api = run(NEW_MOD, 'recent_reboots', [''])
        save('opt12_default', out)
        self.assertIn('SSRs: 6  |  REBOOTED: 1  |  NOT REPORTING: 2  |  UPTIME UNKNOWN: 0', out)
        (atl,) = self.section(out, 'REBOOTED IN THE LAST 24h')
        self.assertEqual(atl[:4], ['ATL-BRANCH-01', 'ATL-BR01-SSR1', '1h', '30m'])
        self.assertEqual(' '.join(atl[4:6]), NEW_MOD.fmt_time(M.NOW - 34 - 5400))
        silent = self.section(out, 'NOT REPORTING (')
        self.assertEqual([l[1] for l in silent], ['DAL-BR02-SSR1', 'DEN-BR04-SSR1'])
        self.assertIn('(2h 15m ago)', out)
        self.assertEqual(silent[-1][-1], 'never')
        self.assertNotIn('TX1022AF0009', out)          # unassigned spare, not connected
        self.assertEqual(len(api.calls), 3)
        self.assertFalse([c for c in api.calls if c[1].startswith('/api/v1/sites/')])
        self.assertEqual([r['finding'] for r in NEW_MOD.LAST_RESULT['rows']],
                         ['REBOOTED', 'NOT REPORTING', 'NOT REPORTING'])

    def test_exactly_at_window_is_not_a_reboot(self):
        out, _ = run(NEW_MOD, 'recent_reboots', ['1'], self.Patched({'90ec77000001': {'uptime': 3600}}))
        self.assertIn('REBOOTED: 0', out)
        self.assertIn('None. Every connected SSR has been up for at least 1h.', out)
        out, _ = run(NEW_MOD, 'recent_reboots', ['1'], self.Patched({'90ec77000001': {'uptime': 3599}}))
        self.assertIn('REBOOTED: 1', out)

    def test_missing_or_invalid_uptime_is_unknown(self):
        for bad in (None, 0, -5, 'abc', {}):
            with self.subTest(uptime=bad):
                out, _ = run(NEW_MOD, 'recent_reboots', [''],
                             self.Patched({'90ec77000001': {'uptime': bad}}))
                self.assertIn('REBOOTED: 0  |  NOT REPORTING: 2  |  UPTIME UNKNOWN: 1', out)
                self.assertIn('UPTIME UNKNOWN (connected, but Mist reported no uptime): '
                              'ATL-BR01-SSR1', out)

    def test_order_ms_timestamps_and_unassigned(self):
        changes = {'90ec77000003': {'uptime': 600},
                   '90ec77000004': {'uptime': 7200, 'last_seen': (M.NOW - 15) * 1000},
                   'extra': {'id': 'spare', 'mac': '90ec77000010', 'name': 'SPARE-SSR',
                             'status': 'connected', 'uptime': 120, 'last_seen': M.NOW - 5}}
        out, _ = run(NEW_MOD, 'recent_reboots', ['48', ], self.Patched(changes))
        rows = self.section(out, 'REBOOTED IN THE LAST 48h')
        self.assertEqual([r[1] for r in rows], ['SPARE-SSR', 'HQ-DC-SSR-A', 'ATL-BR01-SSR1',
                                                'HQ-DC-SSR-B'])
        self.assertEqual(rows[0][0], '(UNASSIGNED)')
        hq_b = [r for r in NEW_MOD.LAST_RESULT['rows'] if r['ssr'] == 'HQ-DC-SSR-B'][0]
        self.assertEqual(hq_b['booted_at'], NEW_MOD.fmt_time(M.NOW - 15 - 7200))

    def test_bad_input_and_cancel(self):
        out, _ = run(NEW_MOD, 'recent_reboots', ['0', '200', 'x', '2'])
        self.assertEqual(out.count('Enter a whole number from 1 to 168'), 3)
        self.assertIn('UP LESS THAN 2h', out)
        out, api = run(NEW_MOD, 'recent_reboots', ['q'])
        self.assertEqual(api.calls, [])


class Bgp(unittest.TestCase):
    def blocks(self, out):
        """{site: [row words, ...]} from the per-site tables."""
        found = {}
        for part in out.split('\n SITE: ')[1:]:
            name, rest = part.split('\n', 1)
            lines = rest.split('\n\n', 1)[0].splitlines()[2:]
            found[name] = [l.split() for l in lines if l.strip()]
        return found

    def test_all_sites(self):
        out, api = run(NEW_MOD, 'bgp_neighbor_status', ['ALL', ''])
        save('opt13_all', out)
        self.assertIn('NEIGHBORS: 5  |  ESTABLISHED: 3  |  NOT ESTABLISHED: 1  |  UNKNOWN STATE: 1', out)
        blocks = self.blocks(out)
        self.assertEqual(list(blocks), ['DAL-BRANCH-02', 'HQ-DATACENTER', 'ATL-BRANCH-01'])
        self.assertEqual(blocks['DAL-BRANCH-02'][0][3], 'UNKNOWN')        # no state is never good
        self.assertEqual([r[3] for r in blocks['HQ-DATACENTER']], ['ACTIVE', 'ESTABLISHED', 'ESTABLISHED'])
        self.assertIn('106d 11h 50m', out)
        self.assertEqual(blocks['ATL-BRANCH-01'][0][2], '65020')           # AS sent as a string
        bgp_calls = [c for c in api.calls if c[1].endswith('/stats/bgp_peers/search')]
        self.assertEqual(len(bgp_calls), 3)                                # 'next' links followed
        self.assertNotIn('site_id', bgp_calls[0][2])
        self.assertEqual(NEW_MOD.LAST_RESULT['option'], 'OPTION 13')
        self.assertEqual(len(NEW_MOD.LAST_RESULT['rows']), 5)

    def test_site_problems_only(self):
        out, api = run(NEW_MOD, 'bgp_neighbor_status', ['hq', 'p'])
        save('opt13_hq_problems', out)
        self.assertIn('BGP NEIGHBORS | HQ-DATACENTER (PROBLEMS ONLY)', out)
        self.assertEqual(self.blocks(out), {'HQ-DATACENTER': [
            ['HQ-DC-SSR-A', '192.0.2.33', '65001', 'ACTIVE', '-', '0', '/', '0', 'INTERNET']]})
        bgp_calls = [c for c in api.calls if c[1].endswith('/stats/bgp_peers/search')]
        self.assertEqual(bgp_calls[0][2]['site_id'], M.S_HQ)
        self.assertEqual([r['state'] for r in NEW_MOD.LAST_RESULT['rows']], ['ACTIVE'])

    def test_all_established_and_none(self):
        out, _ = run(NEW_MOD, 'bgp_neighbor_status', ['atl', 'p'])
        self.assertIn('All 1 BGP neighbors are ESTABLISHED.', out)
        out, _ = run(NEW_MOD, 'bgp_neighbor_status', ['phx', ''])
        self.assertIn('No BGP neighbors reported.', out)
        out, api = run(NEW_MOD, 'bgp_neighbor_status', ['q'])
        self.assertFalse([c for c in api.calls if 'bgp_peers' in c[1]])

    def test_state_values(self):
        f = NEW_MOD.bgp_state
        self.assertEqual(f({'state': 'established'}), 'ESTABLISHED')
        self.assertEqual(f({'state': 'open_sent'}), 'OPEN_SENT')
        for peer in ({}, {'state': None}, {'state': ''}, {'state': 7}, {'state': ['x']}):
            self.assertEqual(f(peer), 'UNKNOWN')


class Drift(unittest.TestCase):
    def test_reference_site(self):
        out, _ = run(NEW_MOD, 'config_drift_check', ['1', 'atl', 'ALL'])
        save('opt8_reference', out)
        self.assertIn('SITES CHECKED: 4', out)
        self.assertIn('MISSING', out)
        self.assertIn('expected ipv4', out)
        self.assertIn('PLACEHOLDER', out)
        self.assertIn('WHITESPACE', out)
        self.assertNotIn('not-a-real-secret', out)
        self.assertIn('HQ-DATACENTER', out)

    def test_baseline_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'baseline.json')
            with open(path, 'w') as fh:
                json.dump({'required': {'SITE_CODE': '^[A-Z]{3}[0-9]{2}$', 'LAN_SUBNET': 'cidr',
                                        'WAN1_IP': 'ipv4', 'NTP_SERVER': ''}}, fh)
            out, _ = run(NEW_MOD, 'config_drift_check', ['2', path, 'ALL'])
            save('opt8_file', out)
            self.assertIn('SITES CHECKED: 5', out)
            self.assertIn('PASS', out)
            bad = os.path.join(tmp, 'bad.json')
            with open(bad, 'w') as fh:
                fh.write('{"required": {"X": "[unclosed"}}')
            out, _ = run(NEW_MOD, 'config_drift_check', ['2', bad])
            self.assertIn('Could not load baseline', out)
            out, _ = run(NEW_MOD, 'config_drift_check', ['2', os.path.join(tmp, 'missing.json')])
            self.assertIn('Could not load baseline', out)


class Export(unittest.TestCase):
    def test_csv_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                NEW_MOD.LAST_RESULT.update({'captured': None, 'rows': []})
                out, _ = run(NEW_MOD, 'export_last_result', [])
                self.assertIn('Nothing to export yet', out)
                run(NEW_MOD, 'list_all_site_variables', ['0'])
                out, _ = run(NEW_MOD, 'export_last_result', ['c', ''])
                save('export_csv', out)
                files = [f for f in os.listdir(tmp) if f.endswith('.csv')]
                self.assertEqual(len(files), 1)
                with open(files[0]) as fh:
                    data = list(csv.DictReader(fh))
                self.assertEqual(len(data), 32)
                body = open(files[0]).read()
                self.assertNotIn('not-a-real-secret', body)
                self.assertIn("'=1+1", body)          # formula neutralized
                out, _ = run(NEW_MOD, 'export_last_result', ['c', files[0]])
                self.assertIn('already exists', out)
                run(NEW_MOD, 'peer_path_status', ['hq'])
                out, _ = run(NEW_MOD, 'export_last_result', ['j', 'paths.json'])
                doc = json.load(open('paths.json'))
                self.assertEqual(doc['row_count'], 4)
                self.assertEqual(doc['version'], NEW_MOD.VERSION)
                self.assertNotIn(M.TOKEN, open('paths.json').read())
                for opt, func, inputs in (('OPTION 1', 'variable_lookup', ['10.0.0.53']),
                                          ('OPTION 3', 'network_lookup', ['10.20.1.0/24']),
                                          ('OPTION 4', 'ssr_health_snapshot', ['hq']),
                                          ('OPTION 5', 'device_lookup', ['HQ-DC']),
                                          ('OPTION 6', 'alarms_and_events', ['hq', '', '']),
                                          ('OPTION 8', 'config_drift_check', ['1', 'atl', 'ALL']),
                                          ('OPTION 9', 'org_health_sweep', ['a']),
                                          ('OPTION 10', 'org_audit_log', ['168', '', '']),
                                          ('OPTION 11', 'firmware_compliance', ['', '']),
                                          ('OPTION 12', 'recent_reboots', ['']),
                                          ('OPTION 13', 'bgp_neighbor_status', ['ALL', ''])):
                    run(NEW_MOD, func, inputs)
                    self.assertEqual(NEW_MOD.LAST_RESULT['option'], opt)
                    self.assertTrue(NEW_MOD.LAST_RESULT['rows'])
            finally:
                os.chdir(cwd)


    def test_csv_safe_prefixes(self):
        f = NEW_MOD.csv_safe
        for text in ('=1+1', '+1', '@SUM(A1)', '-cmd', '\t=1+1', '\r=1+1'):
            self.assertEqual(f(text), "'" + text)
        for text in ('-5', '-1.5', '10.0.0.1', 'HQ', '', None):
            self.assertEqual(f(text), '' if text is None else text)


class RateLimit(unittest.TestCase):
    """HTTP 429 waits for Mist's Retry-After (1 to 30 s), else the 1/2/4 s backoff."""

    def waits_for(self, headers_list, final=200):
        class R(object):
            def __init__(self, code, headers):
                self.status_code, self.headers = code, headers

            def json(self):
                return {'ok': True}
        replies = [R(429, h) for h in headers_list] + [R(final, {})]
        waits, out = [], io.StringIO()
        with mock.patch.object(requests.Session, 'get', lambda s, url, **kw: replies.pop(0)), \
                mock.patch.object(NEW_MOD.time, 'sleep', waits.append), \
                mock.patch.object(NEW_MOD.time, 'time', lambda: M.NOW), \
                contextlib.redirect_stdout(out):
            client = NEW_MOD.MistClient('https://api.mist.com', M.ORG, M.TOKEN)
            try:
                result = client.get('/api/v1/self')
            except RuntimeError as exc:
                result = exc
        return waits, out.getvalue(), result

    def test_retry_after_values(self):
        import email.utils
        later = email.utils.formatdate(M.NOW + 7, usegmt=True)
        for header, expected in (({'Retry-After': '3'}, 3), ({'Retry-After': '120'}, 30),
                                 ({'Retry-After': '0'}, 1), ({'Retry-After': 'abc'}, 1),
                                 ({'Retry-After': '-5'}, 1), ({}, 1), (None, 1),
                                 ({'Retry-After': later}, 7)):
            with self.subTest(header=header):
                waits, out, result = self.waits_for([header])
                self.assertEqual(waits, [expected])
                self.assertEqual(result, {'ok': True})
                self.assertEqual(out, ' Mist rate limit hit, waiting {}s (retry 1 of 3) ...\n'.format(expected))

    def test_fallback_backoff_and_attempt_limit(self):
        waits, _, result = self.waits_for([{}, {'Retry-After': 'x'}, {}], final=429)
        self.assertEqual(waits, [1, 2, 4])
        self.assertIsInstance(result, RuntimeError)
        self.assertIn('HTTP 429', str(result))

    def test_long_wait_message(self):
        waits, out, _ = self.waits_for([{'Retry-After': '12'}])
        self.assertEqual(waits, [12])
        self.assertEqual(out, ' Mist rate limit hit, waiting 12s (retry 1 of 3) ...\n')

    def test_backoff_notices_number_each_retry(self):
        waits, out, _ = self.waits_for([{}, {}, {}], final=429)
        self.assertEqual(out, ' Mist rate limit hit, waiting 1s (retry 1 of 3) ...\n'
                              ' Mist rate limit hit, waiting 2s (retry 2 of 3) ...\n'
                              ' Mist rate limit hit, waiting 4s (retry 3 of 3) ...\n')

    def test_server_error_notice(self):
        class R(object):
            def __init__(self, code):
                self.status_code, self.headers = code, {}

            def json(self):
                return {'ok': True}
        replies = [R(503), R(500), R(200)]
        out = io.StringIO()
        with mock.patch.object(requests.Session, 'get', lambda s, url, **kw: replies.pop(0)), \
                mock.patch.object(NEW_MOD.time, 'sleep', lambda s: None), contextlib.redirect_stdout(out):
            NEW_MOD.MistClient('https://api.mist.com', M.ORG, M.TOKEN).get('/api/v1/self')
        self.assertEqual(out.getvalue(), ' Mist server error 503, waiting 1s (retry 1 of 3) ...\n'
                                         ' Mist server error 500, waiting 2s (retry 2 of 3) ...\n')


class NetworkRetry(unittest.TestCase):
    """A dropped connection or timeout is retried once; TLS/proxy errors never."""

    def attempt(self, replies):
        class R(object):
            status_code, headers = 200, {}

            def json(self):
                return {'ok': True}
        calls, waits = [], []

        def fake_get(session, url, **kw):
            calls.append(url)
            item = replies.pop(0)
            if isinstance(item, Exception):
                raise item
            return R()
        self.out = io.StringIO()
        with mock.patch.object(requests.Session, 'get', fake_get), \
                mock.patch.object(NEW_MOD.time, 'sleep', waits.append), contextlib.redirect_stdout(self.out):
            client = NEW_MOD.MistClient('https://api.mist.com', M.ORG, M.TOKEN)
            try:
                return client.get('/api/v1/self'), calls, waits
            except Exception as exc:
                return exc, calls, waits

    def test_timeout_then_success(self):
        result, calls, waits = self.attempt([requests.exceptions.ReadTimeout('slow'), 'ok'])
        self.assertEqual(result, {'ok': True})
        self.assertEqual((len(calls), waits), (2, [2]))
        self.assertEqual(self.out.getvalue(),
                         ' Connection to Mist lost (Timeout), retrying in 2s (retry 1 of 1) ...\n')

    def test_two_connection_errors_fail_cleanly(self):
        result, calls, waits = self.attempt([requests.ConnectionError('reset'),
                                             requests.ConnectionError('reset'), 'ok'])
        self.assertIsInstance(result, RuntimeError)
        self.assertIn('could not reach Mist (ConnectionError)', str(result))
        self.assertNotIn('\n', str(result))
        self.assertEqual((len(calls), waits), (2, [2]))
        self.assertEqual(self.out.getvalue(),
                         ' Connection to Mist lost (ConnectionError), retrying in 2s (retry 1 of 1) ...\n')

    def test_tls_and_proxy_errors_not_retried(self):
        for exc in (requests.exceptions.SSLError('bad cert'),
                    requests.exceptions.ProxyError('proxy')):
            with self.subTest(exc=type(exc).__name__):
                result, calls, waits = self.attempt([exc, 'ok'])
                self.assertIs(type(result), type(exc))
                self.assertEqual((len(calls), waits), (1, []))
                self.assertEqual(self.out.getvalue(), '')

    def test_notice_never_overprints_progress(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True
        term = Terminal()
        with mock.patch.object(sys, 'stdout', term):
            NEW_MOD.progress(1, 5)
            NEW_MOD.retry_notice('Mist server error 503, waiting 1s (retry 1 of 3) ...')
            NEW_MOD.progress(2, 5)
            NEW_MOD.finish_progress()
        text = term.getvalue()
        before, after = text.split(' Mist server error 503')
        self.assertTrue(before.endswith('\r'))                 # counter cleared, cursor at column 0
        self.assertEqual(before.rsplit('\r', 2)[-2], ' ' * 38)  # ...by overwriting it with spaces
        self.assertTrue(after.startswith(', waiting 1s (retry 1 of 3) ...\n\r  Scanning site   2 of 5'))
        self.assertFalse(NEW_MOD.PROGRESS_ACTIVE)


class SettingsCache(unittest.TestCase):
    """Site settings are reused for 5 minutes; errors are never cached."""

    def session(self, steps, api):
        """Run (function, inputs, clock) steps on ONE client; return outputs and /setting calls."""
        clock = {'now': M.NOW}
        results = []
        with mock.patch.object(requests.Session, 'get', lambda s, url, **kw: api(s, url, **kw)), \
                mock.patch.object(NEW_MOD.time, 'time', lambda: clock['now']), \
                mock.patch.object(NEW_MOD.time, 'sleep', lambda s: None):
            client = NEW_MOD.MistClient('https://api.mist.com', M.ORG, M.TOKEN)
            for func, inputs, offset in steps:
                clock['now'] = M.NOW + offset
                feed = iter(inputs + [''] * 5)
                out = io.StringIO()
                before = len([c for c in api.calls if c[1].endswith('/setting')])
                def fake_input(prompt=''):
                    value = next(feed)
                    sys.stdout.write(prompt + value + '\n')
                    return value
                with mock.patch.object(builtins, 'input', fake_input), contextlib.redirect_stdout(out):
                    getattr(NEW_MOD, func)(client)
                after = len([c for c in api.calls if c[1].endswith('/setting')])
                results.append((out.getvalue(), after - before))
        return results

    def test_reuse_and_expiry(self):
        api = M.MockMist()
        (o1, n1), (o2, n2), (o3, n3), (o4, n4) = self.session(
            [('variable_lookup', ['SITE_CODE'], 0), ('variable_lookup', ['SITE_CODE'], 60),
             ('config_drift_check', ['1', '1', 'ALL'], 120),
             ('variable_lookup', ['SITE_CODE'], 60 + NEW_MOD.SETTINGS_CACHE_SECONDS + 1)], api)
        self.assertGreater(n1, 0)
        self.assertEqual((n2, n3), (0, 0))       # within 5 minutes: no new /setting calls
        self.assertEqual(n4, n1)                 # after expiry: every site read again
        self.assertEqual(o1, o2)
        self.assertEqual(o1, o4)
        first, _ = run(NEW_MOD, 'variable_lookup', ['SITE_CODE'])
        self.assertEqual(o1, first)              # first run prints exactly what it did before

    def test_errors_not_cached(self):
        api = M.MockMist(fail_settings={M.S_HQ: 500})
        (_, n1), (_, n2) = self.session([('variable_lookup', ['SITE_CODE'], 0),
                                         ('variable_lookup', ['SITE_CODE'], 30)], api)
        self.assertGreaterEqual(n2, 1)           # the failing site is asked again

    def test_cached_copy_is_independent(self):
        with mock.patch.object(NEW_MOD.time, 'time', lambda: M.NOW):
            client = type('C', (), {})()
            client.get = lambda path: {'vars': {'A': '1'}}
            first = NEW_MOD.site_settings(client, 's1')
            first['vars']['A'] = 'changed'
            client.get = None                    # a cache hit must not call the API
            self.assertEqual(NEW_MOD.site_settings(client, 's1'), {'vars': {'A': '1'}})


class MainMenu(unittest.TestCase):
    def test_menu_dispatch(self):
        api = M.MockMist()
        feed = iter(['x', '4', 'hq', '', '5', 'TX1022AF0001', '', 'q'])
        out = io.StringIO()
        env = {'MIST_ORG_ID': M.ORG, 'MIST_API_TOKEN': M.TOKEN}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(requests.Session, 'get', lambda s, url, **kw: api(s, url, **kw)), \
                mock.patch.object(builtins, 'input', lambda p='': (sys.stdout.write(p), next(feed))[1]), \
                contextlib.redirect_stdout(out):
            NEW_MOD.main()
        text = out.getvalue()
        save('main_menu', text.split('Selection:')[0])
        self.assertIn('Invalid selection.', text)
        self.assertIn('SSR HEALTH SNAPSHOT | HQ-DATACENTER', text)
        self.assertIn('ATL-BR01-SSR1', text)
        self.assertIn('Goodbye.', text)

    def test_api_call_footer_options_4_to_8_only(self):
        api = M.MockMist()
        feed = iter(['1', 'SITE_CODE', '', '4', 'hq', '', 'q'])
        out = io.StringIO()
        env = {'MIST_ORG_ID': M.ORG, 'MIST_API_TOKEN': M.TOKEN}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(requests.Session, 'get', lambda s, url, **kw: api(s, url, **kw)), \
                mock.patch.object(builtins, 'input', lambda p='': (sys.stdout.write(p), next(feed))[1]), \
                contextlib.redirect_stdout(out):
            NEW_MOD.main()
        text = out.getvalue()
        opt1, opt4 = text.split('SSR HEALTH SNAPSHOT BY SITE')
        self.assertNotIn('API CALLS', opt1)
        _, alone = run(NEW_MOD, 'ssr_health_snapshot', ['hq'])
        self.assertIn(' API CALLS: {}\n'.format(len(alone.calls)), opt4)
        self.assertNotIn('NOTE: this run used', opt4)

    def test_api_call_warning(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            NEW_MOD.print_api_calls(999)
            NEW_MOD.print_api_calls(1250)
        self.assertEqual(out.getvalue(), ' API CALLS: 999\n API CALLS: 1250\n'
                         ' NOTE: this run used about 25% of the Mist limit of 5,000 calls per hour.\n')

    def test_bad_host(self):
        with mock.patch.dict(os.environ, {'MIST_HOST': 'http://api.mist.com', 'MIST_ORG_ID': M.ORG,
                                          'MIST_API_TOKEN': M.TOKEN}), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                NEW_MOD.main()
        self.assertIn('HTTPS origin', str(ctx.exception))


class Robustness(unittest.TestCase):
    """No option may crash on API errors or on malformed / unexpected data.

    An option may only fail with the exception types main() reports cleanly
    (RuntimeError, ValueError, requests.RequestException)."""
    CAUGHT = (RuntimeError, ValueError, requests.RequestException)
    OPTIONS = [
        ('variable_lookup', ['LAN_SUBNET']), ('variable_lookup', ['10.0.0.53']),
        ('list_all_site_variables', ['0']), ('network_lookup', ['10.20.1.0/24']),
        ('ssr_health_snapshot', ['hq']), ('device_lookup', ['90ec77000003']),
        ('device_lookup', ['HQ']), ('alarms_and_events', ['hq', '', '']),
        ('peer_path_status', ['hq']), ('peer_path_status', ['ALL']),
        ('config_drift_check', ['1', '1', 'ALL']),
        ('org_health_sweep', ['a']), ('org_health_sweep', ['p']),
        ('org_audit_log', ['', '', '']), ('org_audit_log', ['168', 'hq', 'a']),
        ('firmware_compliance', ['', '']), ('firmware_compliance', ['>=6.2', 'a']),
        ('recent_reboots', ['']), ('recent_reboots', ['168']),
        ('bgp_neighbor_status', ['ALL', '']), ('bgp_neighbor_status', ['hq', 'p']),
    ]

    def attempt(self, func, inputs, api):
        try:
            run(NEW_MOD, func, inputs + [''] * 10, api)
        except RecursionError:
            raise
        except self.CAUGHT:
            pass

    def test_http_errors_everywhere(self):
        class Status(M.MockMist):
            def __init__(self, code, only):
                M.MockMist.__init__(self)
                self.code, self.only = code, only

            def __call__(self, session, url, params=None, **kw):
                if self.only in url:
                    self.calls.append(('GET', url, params))
                    return M.Resp(self.code, {})
                return M.MockMist.__call__(self, session, url, params=params, **kw)
        for code in (401, 403, 404, 429, 500):
            for only in ('/sites', '/inventory', '/stats/devices', '/setting', '/alarms',
                         '/events', '/vpn_peers', '/gatewaytemplates', '/networks', '/logs',
                         '/bgp_peers'):
                for func, inputs in self.OPTIONS:
                    with self.subTest(code=code, endpoint=only, option=func):
                        self.attempt(func, inputs, Status(code, only))

    def test_malformed_payloads(self):
        import random

        def junk(rng, depth=0):
            kinds = ['none', 'int', 'float', 'str', 'bool', 'neg', 'unicode'] + (['list', 'dict'] if depth < 2 else [])
            k = rng.choice(kinds)
            if k == 'list':
                return [junk(rng, depth + 1) for _ in range(rng.randint(0, 3))]
            if k == 'dict':
                return {rng.choice(['id', 'name', 'mac', 'site_id', 'status', 'up', 'results', 'vars', 'if_stat']):
                        junk(rng, depth + 1) for _ in range(rng.randint(0, 4))}
            return {'none': None, 'int': rng.randint(0, 99), 'float': rng.random() * 1e3,
                    'str': rng.choice(['', 'x', 'UP', '10.0.0.1', '{{X}}', '=cmd', 'a' * 300]),
                    'bool': rng.random() < .5, 'neg': -rng.randint(1, 10 ** 6),
                    'unicode': 'Unicode-\u30b5\u30a4\u30c8'}[k]

        class Mutant(M.MockMist):
            def __init__(self, seed):
                M.MockMist.__init__(self)
                self.rng = random.Random(seed)

            def mutate(self, value):
                if self.rng.random() < 0.08:
                    return junk(self.rng)
                if isinstance(value, dict):
                    return {k: self.mutate(v) for k, v in value.items() if self.rng.random() > 0.05}
                if isinstance(value, list):
                    return [self.mutate(v) for v in value]
                return value

            def __call__(self, session, url, params=None, **kw):
                resp = M.MockMist.__call__(self, session, url, params=params, **kw)
                return M.Resp(200, self.mutate(resp.json())) if resp.status_code == 200 else resp
        for seed in range(60):
            for func, inputs in self.OPTIONS:
                with self.subTest(seed=seed, option=func):
                    self.attempt(func, inputs, Mutant(seed))


class Python36(unittest.TestCase):
    def test_non_ascii_terminal_does_not_crash(self):
        raw = io.BytesIO()
        ascii_out = io.TextIOWrapper(raw, encoding='ascii')
        with mock.patch.object(sys, 'stdout', ascii_out):
            NEW_MOD.safe_console()
            print('SITE: Z\u00fcrich-B\u00fcro')
            sys.stdout.flush()
            written = raw.getvalue()
            sys.stdout.detach()   # keep the wrapper from closing raw on cleanup
        self.assertIn(b'SITE: Z?rich-B?ro', written)

    def test_no_python37_only_syntax(self):
        import ast
        with open(NEW) as fh:
            tree = ast.parse(fh.read())
        for node in ast.walk(tree):
            self.assertNotIsInstance(node, getattr(ast, 'JoinedStr', ()), 'f-string found')
            self.assertNotIsInstance(node, getattr(ast, 'NamedExpr', ()), 'walrus found')


# Published examples in docs/sample-output, regenerated from the mocked API.
# Run with UPDATE_SAMPLES=1 to rewrite them after an intended output change.
DOCS_SAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'docs', 'sample-output')
DOC_SCENARIOS = [
    ('opt1_ip', 'variable_lookup', ['10.0.0.53']),
    ('opt3_match', 'network_lookup', ['10.20.1.0/24']),
    ('opt4_hq', 'ssr_health_snapshot', ['hq']),
    ('opt5_serial', 'device_lookup', ['tx1022af0003']),
    ('opt6_hq', 'alarms_and_events', ['hq', '', '']),
    ('opt7_all', 'peer_path_status', ['ALL']),
    ('opt8_reference', 'config_drift_check', ['1', 'atl', 'ALL']),
    ('opt9_all', 'org_health_sweep', ['a']),
    ('opt10_all', 'org_audit_log', ['', '', '']),
    ('opt11_default', 'firmware_compliance', ['', '']),
    ('opt12_default', 'recent_reboots', ['']),
    ('opt13_all', 'bgp_neighbor_status', ['ALL', '']),
]


def as_terminal(text):
    """Drop the progress checkpoints printed only when output is redirected.

    In a terminal the counter is one line that is erased before the report,
    so the published examples show what an operator actually sees."""
    return ''.join(l for l in text.splitlines(True)
                   if not re.match(r'  Scanning site \d+ of \d+ \.\.\.$', l.rstrip('\n')))


class Samples(unittest.TestCase):
    """docs/sample-output and the README excerpts must match real output."""

    def current(self):
        docs = {}
        for name, func, inputs in DOC_SCENARIOS:
            docs[name] = as_terminal(run(NEW_MOD, func, inputs)[0])
        NEW_MOD.LAST_RESULT.update({'captured': None, 'rows': []})   # menu as on start-up
        feed = iter(['q'])
        out = io.StringIO()
        with mock.patch.dict(os.environ, {'MIST_ORG_ID': M.ORG, 'MIST_API_TOKEN': M.TOKEN}), \
                mock.patch.object(builtins, 'input', lambda p='': (sys.stdout.write(p), next(feed))[1]), \
                contextlib.redirect_stdout(out):
            NEW_MOD.main()
        docs['main_menu'] = out.getvalue().split('Selection:')[0]
        return docs

    def test_docs_match_real_output(self):
        docs = self.current()
        if os.environ.get('UPDATE_SAMPLES') == '1':
            for name, text in docs.items():
                with open(os.path.join(DOCS_SAMPLES, name + '.txt'), 'w', encoding='utf-8') as fh:
                    fh.write(text)
        published = sorted(f[:-4] for f in os.listdir(DOCS_SAMPLES) if f.endswith('.txt'))
        self.assertEqual(published, sorted(docs))
        for name, text in docs.items():
            with self.subTest(sample=name):
                with open(os.path.join(DOCS_SAMPLES, name + '.txt'), encoding='utf-8') as fh:
                    self.assertEqual(fh.read(), text,
                                     'docs/sample-output/{}.txt is stale; rerun with UPDATE_SAMPLES=1'.format(name))

    def test_readme_excerpts_match(self):
        docs = self.current()
        readme = os.path.join(os.path.dirname(DOCS_SAMPLES), os.pardir, 'README.md')
        with open(readme, encoding='utf-8') as fh:
            section = fh.read().split('## Sample output', 1)[1].split('\n## ', 1)[0]
        blocks = re.findall(r'```text\n(.*?)```', section, re.S)
        self.assertTrue(blocks)
        for block in blocks:
            with self.subTest(block=block.splitlines()[0]):
                self.assertTrue(any(block in text for text in docs.values()),
                                'README sample excerpt no longer matches real output')


class Source(unittest.TestCase):
    def test_get_only_source(self):
        import re
        with open(NEW) as fh:
            src = fh.read()
        self.assertFalse(re.search(r'\.(post|put|patch|delete|request)\s*\(', src))
        self.assertEqual(len(re.findall(r'session\.get\(', src)), 1)

    def test_line_length(self):
        with open(NEW, encoding='utf-8') as fh:
            long_lines = [(n, len(l.rstrip('\n'))) for n, l in enumerate(fh, 1) if len(l.rstrip('\n')) > 100]
        self.assertEqual(long_lines, [], 'script lines over 100 characters (line, length)')


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], '-v'])
