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


class Legacy(unittest.TestCase):
    """Options 1-3 must produce byte-identical output to the previous release."""

    def test_identical_to_previous(self):
        if not OLD_MOD:
            self.skipTest('no previous version given')
        for name, func, inputs, kw in LEGACY:
            with self.subTest(name):
                new, api_new = run(NEW_MOD, func, inputs, M.MockMist(**kw))
                old, api_old = run(OLD_MOD, func, inputs, M.MockMist(**kw))
                self.assertEqual(new, old)
                self.assertEqual(api_new.calls, api_old.calls)
                save(name, new)

    def test_expected_content(self):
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
                                          ('OPTION 8', 'config_drift_check', ['1', 'atl', 'ALL'])):
                    run(NEW_MOD, func, inputs)
                    self.assertEqual(NEW_MOD.LAST_RESULT['option'], opt)
                    self.assertTrue(NEW_MOD.LAST_RESULT['rows'])
            finally:
                os.chdir(cwd)


class MainMenu(unittest.TestCase):
    def test_menu_dispatch(self):
        api = M.MockMist()
        feed = iter(['9', '4', 'hq', '', '5', 'TX1022AF0001', '', 'q'])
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

    def test_bad_host(self):
        with mock.patch.dict(os.environ, {'MIST_HOST': 'http://api.mist.com', 'MIST_ORG_ID': M.ORG,
                                          'MIST_API_TOKEN': M.TOKEN}), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                NEW_MOD.main()
        self.assertIn('HTTPS origin', str(ctx.exception))


class Source(unittest.TestCase):
    def test_get_only_source(self):
        import re
        with open(NEW) as fh:
            src = fh.read()
        self.assertFalse(re.search(r'\.(post|put|patch|delete|request)\s*\(', src))
        self.assertEqual(len(re.findall(r'session\.get\(', src)), 1)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], '-v'])
