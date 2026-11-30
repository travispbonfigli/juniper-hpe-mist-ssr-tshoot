"""Mocked Juniper Mist API used by the regression tests (fictional data)."""
import copy
from urllib.parse import urlparse, parse_qs

NOW = 1795957200  # 2026-11-29 13:00:00 UTC (fixed clock for tests)
ORG = '9a1c0f3e-5b7d-4e21-8c44-0d2f6a8b1e90'
TOKEN = 'TEST-TOKEN-NOT-REAL-0123456789abcdef'

S_ATL = '1f0e7a10-0001-4c3b-9a11-aa0000000001'
S_DAL = '1f0e7a10-0002-4c3b-9a11-aa0000000002'
S_HQ = '1f0e7a10-0003-4c3b-9a11-aa0000000003'
S_PHX = '1f0e7a10-0004-4c3b-9a11-aa0000000004'
S_DEN = '1f0e7a10-0005-4c3b-9a11-aa0000000005'
TPL = '7c2b9e44-1111-4f0a-8d3e-bb0000000001'

SITES = [
    {'id': S_HQ, 'name': 'HQ-Datacenter', 'gatewaytemplate_id': TPL},
    {'id': S_ATL, 'name': 'ATL-Branch-01', 'gatewaytemplate_id': TPL},
    {'id': S_DAL, 'name': 'DAL-Branch-02', 'gatewaytemplate_id': TPL},
    {'id': S_PHX, 'name': 'PHX-Branch-03'},
    {'id': S_DEN, 'name': 'DEN-Branch-04', 'gatewaytemplate_id': TPL},
]

D = lambda n: '00000000-0000-0000-1000-90ec770000{:02d}'.format(n)
INVENTORY = [
    {'id': D(1), 'mac': '90ec77000001', 'serial': 'TX1022AF0001', 'model': 'SSR130', 'name': 'ATL-BR01-SSR1', 'site_id': S_ATL, 'type': 'gateway'},
    {'id': D(2), 'mac': '90ec77000002', 'serial': 'TX1022AF0002', 'model': 'SSR120', 'name': 'DAL-BR02-SSR1', 'site_id': S_DAL, 'type': 'gateway'},
    {'id': D(3), 'mac': '90ec77000003', 'serial': 'TX1022AF0003', 'model': 'SSR1400', 'name': 'HQ-DC-SSR-A', 'site_id': S_HQ, 'type': 'gateway'},
    {'id': D(4), 'mac': '90ec77000004', 'serial': 'TX1022AF0004', 'model': 'SSR1400', 'name': 'HQ-DC-SSR-B', 'site_id': S_HQ, 'type': 'gateway'},
    {'id': D(5), 'mac': '90ec77000005', 'serial': 'TX1022AF0005', 'model': 'SSR120', 'name': 'DEN-BR04-SSR1', 'site_id': S_DEN, 'type': 'gateway'},
    {'id': D(9), 'mac': '90ec77000009', 'serial': 'TX1022AF0009', 'model': 'SSR120', 'name': '', 'site_id': None, 'type': 'gateway'},
]


def ifs(*ports):
    out = {}
    for port, wan, up, ip in ports:
        out[port] = {'port_id': port, 'port_usage': 'wan', 'wan_name': wan, 'up': up, 'ips': [ip] if ip else []}
    out['ge-0/0/3'] = {'port_id': 'ge-0/0/3', 'port_usage': 'lan', 'up': True, 'ips': ['10.20.1.1/24']}
    return out


STATS = [
    {'id': D(1), 'mac': '90ec77000001', 'name': 'ATL-BR01-SSR1', 'site_id': S_ATL, 'status': 'connected',
     'version': '6.3.0-107.r1', 'uptime': 5400, 'last_seen': NOW - 34, 'ip': '10.255.1.11',
     'cpu_stat': {'idle': 88}, 'memory_stat': {'usage': 47},
     'if_stat': ifs(('ge-0/0/0', 'ISP-A-BROADBAND', True, '203.0.113.10/30'),
                    ('ge-0/0/1', 'ISP-B-LTE', True, '198.51.100.22/29'))},
    {'id': D(2), 'mac': '90ec77000002', 'name': 'DAL-BR02-SSR1', 'site_id': S_DAL, 'status': 'disconnected',
     'version': '6.2.5-5.r2', 'uptime': 0, 'last_seen': NOW - 8100, 'ip': '10.255.2.11',
     'if_stat': ifs(('ge-0/0/0', 'ISP-A-BROADBAND', False, ''), ('ge-0/0/1', 'ISP-B-LTE', False, ''))},
    {'id': D(3), 'mac': '90ec77000003', 'name': 'HQ-DC-SSR-A', 'site_id': S_HQ, 'status': 'connected',
     'version': '6.3.0-107.r1', 'uptime': 9201600, 'last_seen': NOW - 12, 'ip': '10.255.0.11',
     'cpu_stat': {'idle': 71}, 'memory_stat': {'usage': 62},
     'if_stat': ifs(('ge-0/0/0', 'MPLS-CORE', True, '172.16.0.2/30'),
                    ('ge-0/0/1', 'DIA-PRIMARY', True, '192.0.2.34/29'),
                    ('ge-0/0/2', 'DIA-SECONDARY', False, ''))},
    {'id': D(4), 'mac': '90ec77000004', 'name': 'HQ-DC-SSR-B', 'site_id': S_HQ, 'status': 'connected',
     'version': '6.3.0-107.r1', 'uptime': 9201544, 'last_seen': NOW - 15, 'ip': '10.255.0.12',
     'cpu_stat': {'idle': 74}, 'memory_stat': {'usage': 58},
     'if_stat': ifs(('ge-0/0/0', 'MPLS-CORE', True, '172.16.0.6/30'),
                    ('ge-0/0/1', 'DIA-PRIMARY', True, '192.0.2.35/29'))},
    {'id': D(5), 'mac': '90ec77000005', 'name': 'DEN-BR04-SSR1', 'site_id': S_DEN, 'status': '',
     'version': '6.2.5-5.r2'},
]

SETTINGS = {
    S_ATL: {'gatewaytemplate_id': TPL, 'vars': {
        'SITE_CODE': 'ATL01', 'LAN_SUBNET': '10.20.1.0/24', 'LAN_GATEWAY': '10.20.1.1',
        'WAN1_IP': '203.0.113.10', 'LOCAL_WEB_SERVER': '10.20.1.50', 'NTP_SERVER': '10.0.0.5',
        'DNS_SERVERS': '10.0.0.53, 10.0.0.54', 'RADIUS_SECRET': 'not-a-real-secret'}},
    S_DAL: {'gatewaytemplate_id': TPL, 'vars': {
        'SITE_CODE': 'TBD', 'LAN_SUBNET': '10.20.2.0/24', 'LAN_GATEWAY': '10.20.2.1 ',
        'WAN1_IP': '203.0.113.', 'LOCAL_WEB_SERVER': '10.20.2.50', 'DNS_SERVERS': '10.0.0.53, 10.0.0.54',
        'RADIUS_SECRET': 'not-a-real-secret', 'TEMP_TEST': '=1+1'}},
    S_HQ: {'vars': {
        'SITE_CODE': 'HQ001', 'LAN_SUBNET': '10.0.0.0/22', 'LAN_GATEWAY': '10.0.0.1',
        'WAN1_IP': '192.0.2.34', 'LOCAL_WEB_SERVER': '10.0.0.50', 'NTP_SERVER': '10.0.0.5',
        'DNS_SERVERS': '10.0.0.53, 10.0.0.54', 'RADIUS_SECRET': 'not-a-real-secret'}},
    S_PHX: {'vars': {}},
    S_DEN: {'gatewaytemplate_id': TPL, 'vars': {
        'SITE_CODE': 'DEN04', 'LAN_SUBNET': '10.20.4.0/24', 'LAN_GATEWAY': '10.20.4.1',
        'WAN1_IP': '{{WAN1_IP}}', 'LOCAL_WEB_SERVER': '10.20.4.50', 'NTP_SERVER': '10.0.0.5',
        'DNS_SERVERS': '10.0.0.53, 10.0.0.54', 'RADIUS_SECRET': 'not-a-real-secret'}},
}

NETWORKS = [
    {'id': 'a0b1c2d3-0000-4000-8000-000000000001', 'name': 'ATL-CORP-LAN', 'subnet': '10.20.1.0/24',
     'vlan_id': 120, 'site_id': S_ATL,
     'tenants': {'ATL-POS': {'addresses': ['10.20.1.64/27']}, 'ATL-STAFF': {'addresses': ['10.20.1.128/25']}}},
    {'id': 'a0b1c2d3-0000-4000-8000-000000000002', 'name': 'BRANCH-GUEST', 'subnet': '172.31.10.0/24',
     'vlan_id': 999},
    {'id': 'a0b1c2d3-0000-4000-8000-000000000003', 'name': 'HQ-SERVERS', 'subnets': [{'subnet': '10.0.0.0/22'}]},
]
TEMPLATES = [{'id': TPL, 'name': 'BRANCH-SSR-STANDARD',
              'port_config': {'ge-0/0/3': {'networks': ['BRANCH-GUEST']}}}]
DEVICE_CFG = {D(3): {'id': D(3), 'port_config': {'ge-0/0/3': {'networks': ['HQ-SERVERS']}}}}

ALARMS = {S_HQ: [
    {'id': 'al1', 'type': 'gateway_wan_port_down', 'severity': 'major', 'group': 'infrastructure',
     'count': 3, 'acked': False, 'timestamp': NOW - 7000, 'last_seen': NOW - 1260,
     'hostnames': ['HQ-DC-SSR-A'], 'macs': ['90ec77000003']},
    {'id': 'al2', 'type': 'device_reboot', 'severity': 'info', 'count': 1, 'acked': True,
     'timestamp': NOW - 50000, 'last_seen': NOW - 50000, 'hostnames': ['HQ-DC-SSR-B'], 'macs': ['90ec77000004']},
    {'id': 'al3', 'type': 'gateway_peer_path_down', 'severity': 'critical', 'count': 1, 'acked': False,
     'timestamp': NOW - 3000, 'last_seen': NOW - 2900, 'hostnames': ['HQ-DC-SSR-A'], 'macs': ['90ec77000003']},
]}
EVENTS = {S_HQ: [
    {'timestamp': NOW - 1260, 'mac': '90ec77000003', 'type': 'GW_PORT_DOWN', 'text': 'Port ge-0/0/2 (DIA-SECONDARY) is down'},
    {'timestamp': NOW - 2900, 'mac': '90ec77000003', 'type': 'GW_VPN_PATH_DOWN', 'text': 'Peer path DIA-SECONDARY to DAL-BR02-SSR1 down'},
    {'timestamp': NOW - 5400, 'mac': '90ec77000004', 'type': 'GW_CONFIGURED', 'text': 'Configuration applied'},
    {'timestamp': NOW - 9000, 'mac': '90ec77000003', 'type': 'GW_ARP_RESOLVED', 'text': 'ARP resolved for 172.16.0.1 on ge-0/0/0'},
]}

# Org audit log: fictional admins only (example.com). before/after carry a
# fake secret so tests can prove it is never printed or exported.
AUDIT = [
    {'id': 'lg1', 'org_id': ORG, 'site_id': S_HQ, 'timestamp': NOW - 600.5, 'admin_id': 'ad1',
     'admin_name': 'Alex Example', 'src_ip': '198.51.100.7',
     'message': 'Updated site setting: RADIUS_SECRET', 'before': {'RADIUS_SECRET': 'not-a-real-secret'},
     'after': {'RADIUS_SECRET': 'not-a-real-secret-2'}},
    {'id': 'lg2', 'org_id': ORG, 'site_id': S_DAL, 'timestamp': NOW - 5400, 'admin_id': 'ad2',
     'admin_name': 'Sam Sample',
     'message': 'Assigned device DAL-BR02-SSR1 to site DAL-Branch-02'},
    {'id': 'lg3', 'org_id': ORG, 'site_id': None, 'timestamp': NOW - 7200, 'admin_id': 'ad1',
     'admin_name': 'Alex Example',
     'message': 'Updated gateway template BRANCH-SSR-STANDARD: port_config ge-0/0/1 changed from '
                'ISP-B-LTE to ISP-B-BROADBAND for every branch using this template'},
    {'id': 'lg4', 'org_id': ORG, 'site_id': S_HQ, 'timestamp': NOW - 30000, 'admin_id': 'ad3',
     'admin_name': 'noc-automation@example.com', 'message': 'Upgraded HQ-DC-SSR-B firmware to 6.3.0-107.r1'},
    {'id': 'lg5', 'org_id': ORG, 'site_id': S_ATL, 'timestamp': NOW - 200000, 'admin_id': 'ad2',
     'admin_name': 'Sam Sample', 'message': 'Created WAN network ATL-CORP-LAN'},
]


def peer(site, router, port, peer_router, peer_port, up, lat, loss, jit, mos):
    return {'site_id': site, 'router_name': router, 'port_id': port, 'peer_router_name': peer_router,
            'peer_port_id': peer_port, 'up': up, 'latency': lat, 'loss': loss, 'jitter': jit, 'mos': mos,
            'uptime': 86400 * 3 if up else 0, 'type': 'svr'}


PEERS = [
    peer(S_HQ, 'HQ-DC-SSR-A', 'ge-0/0/0', 'ATL-BR01-SSR1', 'ge-0/0/0', True, 21, 0.0, 2, 4.4),
    peer(S_HQ, 'HQ-DC-SSR-A', 'ge-0/0/1', 'ATL-BR01-SSR1', 'ge-0/0/1', True, 188, 0.4, 12, 4.0),
    peer(S_HQ, 'HQ-DC-SSR-A', 'ge-0/0/2', 'DAL-BR02-SSR1', 'ge-0/0/0', False, None, None, None, None),
    peer(S_HQ, 'HQ-DC-SSR-B', 'ge-0/0/0', 'ATL-BR01-SSR1', 'ge-0/0/0', True, 19, 0.0, 1, 4.4),
    peer(S_ATL, 'ATL-BR01-SSR1', 'ge-0/0/0', 'HQ-DC-SSR-A', 'ge-0/0/0', True, 21, 0.0, 2, 4.4),
    peer(S_ATL, 'ATL-BR01-SSR1', 'ge-0/0/1', 'HQ-DC-SSR-A', 'ge-0/0/1', True, 188, 0.4, 12, 4.0),
    peer(S_DAL, 'DAL-BR02-SSR1', 'ge-0/0/0', 'HQ-DC-SSR-A', 'ge-0/0/2', False, None, None, None, None),
]



def bgp(site, mac, neighbor, remote_as, state, uptime, rx, tx, vrf='default'):
    out = {'org_id': ORG, 'site_id': site, 'mac': mac, 'neighbor': neighbor, 'neighbor_as': remote_as,
           'local_as': 65010, 'up': state == 'established', 'uptime': uptime, 'rx_routes': rx,
           'tx_routes': tx, 'vrf_name': vrf, 'node': 'node0', 'timestamp': NOW - 30}
    if state is not None:
        out['state'] = state
    return out


BGP = [
    bgp(S_HQ, '90ec77000003', '172.16.0.1', 64512, 'established', 9201000, 1200, 40),
    bgp(S_HQ, '90ec77000003', '192.0.2.33', 65001, 'active', 0, 0, 0, 'INTERNET'),
    bgp(S_HQ, '90ec77000004', '172.16.0.5', 64512, 'established', 9200900, 1198, 40),
    bgp(S_ATL, '90ec77000001', '10.20.1.254', '65020', 'established', 5300, 12, 3, 'CORP'),
    bgp(S_DAL, '90ec77000002', '203.0.113.9', 65001, None, None, None, None),
]

class Resp(object):
    def __init__(self, code, payload):
        self.status_code = code
        self._payload = payload

    def json(self):
        return copy.deepcopy(self._payload)


class MockMist(object):
    """Routes GET requests to the fictional data above and records them."""

    def __init__(self, fail_settings=None, flaky=None):
        self.calls = []
        self.fail_settings = fail_settings or {}   # site_id -> HTTP code
        self.flaky = dict(flaky or {})              # path -> number of 503s first

    def page(self, items, params):
        page = int(params.get('page', 1))
        limit = int(params.get('limit', 100))
        return items[(page - 1) * limit: page * limit]

    def search(self, items, path, params, size=2):
        # Emulate Mist search pagination with a relative 'next' link.
        offset = int(params.get('search_after', 0))
        batch = items[offset: offset + size]
        out = {'results': batch, 'limit': size, 'total': len(items)}
        if offset + size < len(items):
            from urllib.parse import urlencode
            keep = {k: v for k, v in params.items() if k != 'search_after'}
            keep['search_after'] = offset + size
            out['next'] = '{}?{}'.format(path, urlencode(keep))
        return out

    def __call__(self, session, url, params=None, **kw):
        assert kw.get('verify') is True and kw.get('allow_redirects') is False
        parsed = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        q.update({k: str(v) for k, v in (params or {}).items()})
        path = parsed.path
        self.calls.append(('GET', path, q))
        assert session.headers['Authorization'] == 'Token ' + TOKEN
        if self.flaky.get(path):
            self.flaky[path] -= 1
            return Resp(503, {})
        o = '/api/v1/orgs/' + ORG
        if path == o + '/sites':
            return Resp(200, self.page(SITES, q))
        if path == o + '/inventory':
            return Resp(200, self.page(INVENTORY, q))
        if path == o + '/stats/devices':
            return Resp(200, self.page(STATS, q))
        if path == o + '/networks':
            return Resp(200, self.page(NETWORKS, q))
        if path == o + '/gatewaytemplates':
            return Resp(200, self.page(TEMPLATES, q))
        if path == o + '/logs':
            items = [e for e in AUDIT if int(q['start']) <= e['timestamp'] <= int(q['end'])
                     and ('site_id' not in q or e['site_id'] == q['site_id'])]
            items.sort(key=lambda e: -e['timestamp'])
            return Resp(200, {'results': self.page(items, q), 'total': len(items),
                              'start': int(q['start']), 'end': int(q['end']), 'limit': int(q['limit'])})
        if path == o + '/alarms/search':
            items = [dict(a, site_id=sid) for sid, site_alarms in sorted(ALARMS.items())
                     for a in site_alarms if int(q['start']) <= a['last_seen'] <= int(q['end'])]
            return Resp(200, self.search(items, path, q))
        if path == o + '/stats/bgp_peers/search':
            items = [p for p in BGP if 'site_id' not in q or p['site_id'] == q['site_id']]
            return Resp(200, self.search(items, path, q, size=2))
        if path == o + '/stats/vpn_peers/search':
            items = [p for p in PEERS if 'site_id' not in q or p['site_id'] == q['site_id']]
            return Resp(200, self.search(items, path, q, size=3))
        parts = path.strip('/').split('/')
        if parts[:3] == ['api', 'v1', 'sites'] and len(parts) >= 5:
            sid = parts[3]
            rest = '/'.join(parts[4:])
            if rest == 'setting':
                if sid in self.fail_settings:
                    return Resp(self.fail_settings[sid], {})
                return Resp(200, SETTINGS.get(sid, {}))
            if rest == 'stats/devices':
                return Resp(200, self.page([s for s in STATS if s.get('site_id') == sid], q))
            if rest == 'alarms/search':
                items = [a for a in ALARMS.get(sid, []) if int(q['start']) <= a['last_seen'] <= int(q['end'])]
                return Resp(200, self.search(items, path, q))
            if rest == 'devices/events/search':
                items = [e for e in EVENTS.get(sid, []) if int(q['start']) <= e['timestamp'] <= int(q['end'])
                         and ('mac' not in q or e['mac'] == q['mac'])]
                return Resp(200, self.search(items, path, q))
            if parts[4] == 'devices' and len(parts) == 6:
                return Resp(200, DEVICE_CFG.get(parts[5], {'id': parts[5]}))
        return Resp(404, {})
