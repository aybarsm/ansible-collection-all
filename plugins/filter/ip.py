from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import helper, validate, jinja, data as dot

def subnets_collapse(data, *args, **kwargs):
    ret = []
    jinjaObj = jinja.Jinja()
    isOnly = kwargs.get('only', '')
    isPrivateOnly = isOnly in ['pri', 'private']
    isPublicOnly = isOnly in ['pub', 'public']

    isProto = kwargs.get('proto', '')
    isv4Only = isProto in ['4', 'v4', 4]
    isv6Only = isProto in ['6', 'v6', 6]

    for subnet in data:
        addr = helper.ip_as_addr(subnet)
        
        if (isPrivateOnly and jinjaObj.test('public', addr)) or (isPublicOnly and jinjaObj.test('private', addr)):
            continue

        if (isv4Only and jinjaObj.test('ipv6', addr)) or (isv6Only and jinjaObj.test('ipv4', addr)):
            continue

        supernets = list(set(data) - set([subnet]))
        if not any([jinjaObj.test('subnet_of', subnet, supernet) for supernet in supernets]):
            ret.append(subnet)

    return ret
    # return {'filters': list(jinjaObj.get_filters()), 'tests': list(jinjaObj.get_tests())}

class FilterModule(object):
    def filters(self):
        return {
            'subnets_collapse': subnets_collapse,
        }