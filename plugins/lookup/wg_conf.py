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
    ret = peer.get('addr', [])
    
    if peer.filled('routes'):
        ret.extend(peer.get('routes'))
    
    return list(sorted(set(Helper.subnets_collapse(ret))))

def _resolve_routing_entry(addr_entry: str)-> dict:
    addr = Str.before(addr_entry, '/')
    prefix = int(Str.after_last(addr_entry, '/'))
    # addr = Helper.ipaddr(addr_entry, 'address')
    # subnet = Helper.ipaddr(addr_entry, 'address/prefix')
    # network = Helper.ipaddr(addr_entry, 'network')
    # network_subnet = Helper.ipaddr(addr_entry, 'network/prefix')
    
    # # is_v4 = Validate.is_ip_v4(addr_entry)
    # prefix = int(Helper.ipaddr(addr_entry, 'prefix'))

    # use_val = network if subnet == False else subnet
    
    # addr = Helper.ipaddr(addr_entry, 'address')
    
    # subnet = network if subnet == False else subnet
    # prefix = int(Helper.ipaddr(subnet, 'prefix'))
    

    return {
        # 'addr_salt': addr_salt,
        'addr_entry': addr_entry,
        'addr': addr,
        'prefix': prefix,
        # 'subnet': subnet,
        # 'network': network,
        # 'subnet': subnet,
        # 'network_subnet': network_subnet,
        # 'is_v4': is_v4,
        # 'proto': 'v4' if is_v4 else 'v6',
        # 'cmd': {
        #     'prefix': 'ip' if is_v4 else 'ip -6',
        #     'addr': addr if ((is_v4 and prefix == 32) or (not is_v4 and prefix == 128)) else subnet
        # }
    }

def _resolve_routing_cmd(routing: dict, cfg: Fluent, action: str, via: str = '')-> str:
    cmd = [
        routing['cmd']['prefix'],
        'route',
        action,
        routing['subnet'],
        ('dev' if Validate.blank(via) else 'via'),
        (cfg.get('bind') if Validate.blank(via) else via),
    ]

    if cfg.get('routing_cmd_ignore_errors', False) == True:
        cmd.append('|| true')
    
    return ' '.join(cmd)

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        # ret = Fluent({'interface': [], 'peers': {}, '_meta': {}})
        ret = Fluent({'interface': [], 'peers': {}})
        cfg = Fluent(kwargs.pop('config', {}))
        is_quick = cfg.get('quick', False) == True
        
        if cfg.filled('auth'):
            ret.append('interface', f'PrivateKey = {cfg.get('auth')}')
        
        if is_quick:
            if cfg.filled('addr'):
                ret.append('interface', f'Address = {', '.join(Helper.to_iterable(cfg.get('addr')))}')
            
            if cfg.filled('table'):
                ret.append('interface', f'Table = {cfg.get('table')}')
            
            if cfg.filled('dns'):
                ret.append('interface', f'DNS = {cfg.get('dns')}')                
            
            if cfg.filled('mtu'):
                ret.append('interface', f'MTU = {cfg.get('mtu')}')
        
        if cfg.filled('port'):
            ret.append('interface', f'ListenPort = {cfg.get('port')}')
        
        # ret.append('_meta', _resolve_meta(cfg, {'peer': False}))
        
        for peer_cfg in cfg.get('peers', []):
            peer_cfg = Fluent(peer_cfg)
            peer = []
            
            if peer_cfg.filled('auth'):
                peer.append(f'PublicKey = {peer_cfg.get('auth')}')
            
            if peer_cfg.filled('ep'):
                ep_port = peer_cfg.get('port') if peer_cfg.filled('port') else cfg.get('port') if cfg.filled('port') else '51820'
                peer.append(f'Endpoint = {peer_cfg.get('ep')}:{ep_port}')
            
            keepalive = peer_cfg.get('keepalive') if peer_cfg.filled('keepalive') else cfg.get('keepalive')
            if Validate.filled(keepalive):
                peer.append(f'PersistentKeepalive = {str(keepalive)}')
            
            peer_addrs = set(peer_cfg.get('addr', []))
            peer_routes = set([peer_route for peer_route in Helper.subnets_collapse(peer_cfg.get('routes', [])) if peer_route not in peer_addrs])

            peer.append(f'AllowedIPs = {', '.join(list(peer_addrs) + list(peer_routes))}')

            if is_quick and cfg.get('routing', False) == True:
                peer_via = {'v4': '', 'v6': ''}
                for peer_addr_entry in peer_addrs:
                    peer_routing = _resolve_routing_entry(peer_addr_entry)
                    # Helper.dump(['peer_routing', peer_routing])
                    # if Validate.str_endswith(peer_routing['addr'], '.0', '::'):
                    #     Helper.dump(['peer_routing', peer_routing])
                    
                    # if Validate.blank(peer_via[peer_routing['proto']]):
                    #     peer_via[peer_routing['proto']] = peer_routing['addr']

                    # cfg.append('PostUp', _resolve_routing_cmd(peer_routing, cfg, 'add'))
                    # cfg.append('PreDown', _resolve_routing_cmd(peer_routing, cfg, 'del'))
                
                for peer_route_entry in peer_routes:
                    peer_routing = _resolve_routing_entry(peer_route_entry)
                    Helper.dump(['peer_routing', peer_cfg.get('host'), peer_routing])
                    # if Validate.str_endswith(peer_routing['addr'], '.0', '::'):
                    #     Helper.dump(['peer_routing', peer_cfg.get('host'), peer_routing])
                    # if Validate.blank(peer_via[peer_routing['proto']]):
                    #     continue
                    
                    # cfg.append('PostUp', _resolve_routing_cmd(peer_routing, cfg, 'add', peer_via[peer_routing['proto']]))
                    # cfg.append('PreDown', _resolve_routing_cmd(peer_routing, cfg, 'del', peer_via[peer_routing['proto']]))

            ret.set(f'peers.{peer_cfg.get('host')}', peer.copy())
            # ret.append('_meta', _resolve_meta(peer_cfg))
        
        # if is_quick:
        #     if cfg.get('routing', False) == True:
        #         for member in ret.get('_meta'):
        #             if member.get('peer', True) == False:
        #                 continue

        #             for 

        for action in ['PreUp', 'PostUp', 'PreDown', 'PostDown']:
            for cmd in sorted(set(Helper.to_iterable(cfg.get(action, [])))):
                ret.append(f'interface', f'{action} = {cmd}')

        return [ret.all()]