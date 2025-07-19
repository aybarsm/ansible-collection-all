from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import jinja

def _get_local_ipv4_subnets():
    return ['127.0.0.0/8', '10.0.0.0/8', '100.64.0.0/10', '172.16.0.0/12', '192.168.0.0/16']

def _get_local_ipv6_subnets():
    return ['::1/128', 'fc00::/7']

def _get_local_ip_subnets():
    return _get_local_ipv4_subnets() + _get_local_ipv6_subnets()

def ip_local(data):
    jinjaObj = jinja.Jinja()
    
    for local_subnet in _get_local_ip_subnets():
        if (jinjaObj.test('ansible.utils.subnet_of', data, local_subnet)):
            return True

    return False

class TestModule(object):
    def tests(self):
        return {
            'ip_local': ip_local,
        }