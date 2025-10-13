from __future__ import annotations
from typing import Mapping, Optional
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent

DOCUMENTATION = """
    name: wg_conf
    author: aybarsm
    version_added: "0.0.1"
    short_description: Wireguard Config
    description:
      - Wireguard Config
    options:
        config:
            description: Wireguard interface config
            required: True
            type: dict
"""

RETURN = """
    _dict:
        type: dict
"""

def _resolve_addresses(cfg: Fluent)-> list:
    ret = []
    
    for proto in ['v4', 'v6']:
        subnet = str(cfg.get(proto, '')).strip('/')
        if Validate.blank(subnet):
            continue

        addr = Str.before(subnet, '/')
        if '/' not in subnet:
            subnet = Str.finish(addr, ('/32' if proto == 'v4' else '/128'))
        
        ret.append(subnet)
    
    return ret

def _resolve_meta(cfg: Fluent, defaults: Mapping = {})-> dict:
    defaults = dict(defaults)
    ret = Fluent(Data.combine({'addr': {'v4': '', 'v6': ''}, 'routes': {'v4': [], 'v6': []}}, defaults.copy(), recursive = True, list_merge='prepend_rp'))
    
    addresses = _resolve_addresses(cfg)
    for subnet in _resolve_allowed_ips(cfg):
        subnet = str(subnet).strip('/')
        main = 'addr' if subnet in addresses else 'routes'
        addr = Str.before(subnet, '/')
        proto = 'v4' if Validate.is_ip_v4(addr) else 'v6'
        
        if '/' not in str(subnet).strip('/'):
            subnet = Str.finish(addr, ('/32' if proto == 'v4' else '/128'))

        if main == 'addr' and ret.filled(f'{main}.{proto}'):
            main = 'routes'
        
        if main == 'routes':
            ret.append(f'{main}.{proto}', subnet)
        else:
            ret.set(f'{main}.{proto}', subnet)

    return ret.all()

def _resolve_allowed_ips(peer: Fluent)-> list:
    ret = _resolve_addresses(peer)
    if peer.filled('routes'):
        ret.extend(peer.get('routes'))
    
    return list(sorted(set(Helper.subnets_collapse(ret))))

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        ret = Fluent({'interface': {}, 'peers': {}, '_meta': {}})
        cfg = Fluent(kwargs.pop('config', {}))
        is_quick = cfg.get('quick', False) == True
        ret.set('interface.PrivateKey', cfg.get('auth'))
        
        interface_addresses = _resolve_addresses(cfg)
        if is_quick:
            ret.set('interface.Address', ', '.join(interface_addresses)) #type: ignore
            
            if cfg.filled('table'):
                ret.set('interface.Table', cfg.get('table'))
            
            if cfg.filled('dns'):
                ret.set('interface.DNS', cfg.get('dns'))
            
            if cfg.filled('mtu'):
                ret.set('interface.MTU', cfg.get('mtu'))

            for action in ['PreUp', 'PostUp', 'PreDown', 'PostDown']:
                for cmd in Helper.to_iterable(cfg.get(action, [])):
                    ret.set(f'interface.{action}', cmd)
        
        if cfg.filled('port'):
            ret.set('interface.ListenPort', cfg.get('port'))
        
        ret.append('_meta', _resolve_meta(cfg, {'peer': False}))
        
        for peer_cfg in cfg.get('peers', []):
            peer = Fluent()
            peer_cfg = Fluent(peer_cfg)
            peer.set('PublicKey', peer_cfg.get('auth'))
            
            if peer_cfg.filled('ep'):
                peer.set('Endpoint', peer_cfg.get('ep'))
            
            keepalive = peer.get('keepalive') if peer.filled('keepalive') else cfg.get('keepalive')
            if Validate.filled(keepalive):
                peer.set('PersistentKeepalive', keepalive)
            
            peer.set('AllowedIPs', ', '.join(_resolve_allowed_ips(peer_cfg)))

            ret.set(f'peers.{peer_cfg.get('host')}', peer.all())
            ret.append('_meta', _resolve_meta(peer_cfg, {'peer': True}))


        return [ret.all()]