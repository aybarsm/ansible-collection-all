from enum import unique
import re
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent

class Wireguard(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        self._module = None
    
    def get_result(self, module = None):
        self._module = module

        if self.is_op('conf_file'):
            return self.conf_file()
        else:
            return {}
    
    def conf_file(self)-> dict:
        host = self.args('config.host')
        self._set('host', host)
        iface = self.args('config.iface')
        self._set('iface', iface)
        var_facts_common = self.args('config.vars.facts_common')
        self._set('facts', Helper.first_filled(self.host_vars(host, var_facts_common, {}), self.vars(var_facts_common, {}), default={}))
        var_host_secrets = self.args('config.vars.host_secrets')
        self._set('secrets', Helper.first_filled(self.host_vars(host, var_host_secrets, {}), self.vars(var_host_secrets, {}), default={}))

        conf_iface = self._template(self._(f'facts.hosts.{host}.iface.{iface}', {}))
        self._set('conf_iface', Helper.copy(conf_iface))
        conf_group = {}
        group_name = conf_iface.get('group')
        
        if Validate.filled(group_name):
            conf_group = self._template(self._(f'facts.data.common.network.wg.{group_name}', {}))
        
        self._set('conf_group', Helper.copy(conf_group))
        conf = Data.combine(conf_group, conf_iface, recursive=True)
        conf['peers'] = Helper.first_filled(conf_iface.get('peers', {}), conf_group.get('peers', {}), default={})
        interface_table = Data.get(conf, 'interface.table')
        self._set('conf', Helper.copy(conf))
        
        type_ = conf.get('type')
        if type_ not in ['quick', 'go']:
            raise ValueError(f'Invalid Wireguard type [{type_}] for [{host}] [{iface}]. Available: quick, go')

        self._set('type', type_)
        is_quick = type_ == 'quick'
        self._set('is_quick', type_ == 'quick')
        has_quick_hooks = is_quick and interface_table == 'off'
        self._set('has_quick_hooks', has_quick_hooks)
        has_cmd_hooks = type_ == 'go'
        self._set('has_cmd_hooks', has_cmd_hooks)
        has_hooks = has_quick_hooks or has_cmd_hooks
        self._set('has_hooks', has_hooks)        

        self._resolve_wg_interface_conf(host, iface)
        for peer_host, peer_iface in conf.get('peers', {}).items():
            if peer_host == host:
                continue
            self._resolve_wg_peer_conf(peer_host, peer_iface)
        
        for peer_host in sorted(self._('ret.peers', {}).keys()):
            peer_conf_key = f'ret.peers.{peer_host}'
            peer_conf = Helper.copy(self._(f'ret.peers.{peer_host}'))
            self._forget(peer_conf_key)
            self._set(peer_conf_key, Helper.dictsort(peer_conf))
        
        if has_hooks:
            cmd_suffix = str(Data.get(conf, 'hooks.cmd_suffix', '')).strip()
            for hook_main in ['pre', 'post']:
                for hook_sub in ['up', 'down']:
                    key_hook = f'{str(hook_main).title()}{str(hook_sub).title()}' if has_quick_hooks else '_cmd'

                    hooks_rel = self._(f'ret._meta.hooks.{hook_main}.{hook_sub}', [])
                    if Validate.blank(hooks_rel):
                        continue
                    
                    hooks_rel = Helper.group_by(hooks_rel, 'priority')
                    for prio in sorted(Data.map(list(hooks_rel.keys()), lambda key_: int(key_)), reverse=True):
                        hooks = Data.map(
                            sorted(Data.pluck(hooks_rel[str(prio)], 'cmd')),
                            lambda hook_: re.sub(r'\s+', ' ', f'{hook_} {cmd_suffix}').strip()
                        )
                        self._append(f'ret.interface.{key_hook}', hooks, extend=True) 

        self._forget('ret._meta')

        return self._('ret', {}).copy()
    
    def _resolve_wg_interface_conf(self, host: str, iface: str)-> None:
        conf = self._('conf', {})
        conf = Fluent(conf)
        type_ = self._('type')
        is_quick = self._('is_quick')
        has_quick_hooks = self._('has_quick_hooks')
        has_cmd_hooks = self._('has_cmd_hooks')
        has_hooks = self._('has_hooks')
        auth = self._template(self._(f'secrets.{host}.{iface}', {}))

        self._set('ret.interface.PrivateKey', auth.get('pri', ''))
            
        if conf.filled('interface.ep.port'):
            self._set('ret.interface.ListenPort', str(conf.get('interface.ep.port')))
        
        iface_addrs = self._resolve_wg_iface_addresses(host, iface)
        if Validate.blank(iface_addrs):
            raise ValueError(f'Wireguard addresses could not be resolved for [{host}] [{iface}].')
                
        if Validate.filled(iface_addrs):
            iface_cidrs = list(sorted(set(Data.pluck(iface_addrs, 'cidr'))))
            
            if is_quick:
                self._set('ret.interface.Address', ', '.join(iface_cidrs))
            
            if has_cmd_hooks:
                iface_cidrs_cmd = Data.map(
                    iface_cidrs,
                    lambda cidr_: {'priority': 100, 'cmd': f'ip addr add {cidr_} dev {iface}'}
                )
                self._append('ret._meta.hooks.pre.up', iface_cidrs_cmd, extend=True)
                self._append('ret._meta.hooks.pre.up', {'priority': 90, 'cmd': f'ip link set up dev {iface}'})

        if is_quick and conf.filled('interface.table'):
            self._set('ret.interface.Table', str(conf.get('interface.table')))

    def _resolve_wg_peer_conf(self, host: str, iface: str)-> None:
        conf = Data.combine(self._('conf_group', {}), self._template(self._(f'facts.hosts.{host}.iface.{iface}', {})), recursive=True)
        
        conf = Fluent(conf)
        type_ = self._('type')
        is_quick = self._('is_quick')
        has_quick_hooks = self._('has_quick_hooks')
        has_cmd_hooks = self._('has_cmd_hooks')
        has_hooks = self._('has_hooks')
        auth = self._template(self._(f'secrets.{host}.{iface}', {}))
        wg_iface = self._('iface')
        
        self._set(f'ret.peers.{host}.PublicKey', auth.get('pub', ''))
        
        if conf.filled('peer.keepalive'):
            self._set(f'ret.peers.{host}.PersistentKeepalive', str(conf.get('peer.keepalive')))

        if conf.filled('interface.ep.port'):
            ep_port = str(conf.get('interface.ep.port'))

            if conf.blank('interface.ep.addr') and conf.blank('interface.ep.iface'):
                raise ValueError(f'Blank Wireguard endpoint address for [{host}] [{iface}].')

            ep_proto = str(conf.get('interface.ep.proto'))
            if ep_proto not in ['v4', 'v6']:
                raise ValueError(f'Invalid Wireguard endpoint address proto [{ep_proto}] for [{host}] [{iface}]. Available: v4, v6')

            ep_addrs = []
            if conf.filled('interface.ep.addr'):
                ep_addrs = Helper.as_validated_ip_segments(
                    Helper.to_iterable(conf.get('interface.ep.addr')),
                    lambda item_: ValueError(f'Invalid Wireguard endpoint address [{item_['raw']}] for host [{host}] [{iface}]')
                )
                
            elif conf.filled('interface.ep.iface'):
                ep_iface = conf.get('interface.ep.iface')
                ep_addrs = Data.pluck(Data.where(
                    self._template(self._(f'facts.hosts.{host}.ip.all', [])),
                    lambda ip_: ip_['bind'] == ep_iface,
                    [],
                ), '_')
            
            ep_addr = Data.first(
                ep_addrs,
                lambda ip_: ip_['proto'] == ep_proto,
                default = {},
            )

            if Validate.blank(ep_addr):
                raise ValueError(f'Wireguard endpoint address could not be resolved for [{host}] [{iface}].')
            
            self._set(f'ret.peers.{host}.Endpoint', f'{ep_addr['addr']}:{ep_port}')

        iface_addrs = self._resolve_wg_iface_addresses(host, iface)
        if Validate.blank(iface_addrs):
            raise ValueError(f'Wireguard addresses could not be resolved for [{host}] [{iface}].')
        
        routes = Helper.first_filled(
            conf.get('routing.routes', []), 
            self._template(self._(f'facts.data.{host}.ip.subnets', {}))
        )

        if Validate.filled(routes):
            routes = Helper.as_validated_ip_segments(
                routes,
                lambda ip_: ValueError(f'Invalid Wireguard routed IP address entry [{ip_['raw']}] for [{host}] [{iface}]'),
            )
        
        if Validate.is_truthy(conf.get('routing.include_private')):
            routes.extend(Data.pluck(Data.where(
                self._template(self._(f'facts.hosts.{host}.ip.all', [])),
                lambda ip_: Validate.filled(ip_.get('bind')) and Validate.is_truthy(Data.get(ip_, '_.ctrl.pri')),
                default=[]
            ), '_'))
        
        allowed_cidrs = []
        via = {'v4': {}, 'v6': {}}
        for proto in ['v4', 'v6']:
            proto_cidrs = set(Data.pluck(Data.where(
                (iface_addrs + routes),
                lambda ip_: ip_['proto'] == proto
            ), 'cidr'))

            if Validate.filled(proto_cidrs):
                allowed_cidrs.extend(Helper.ip_cidr_merge(proto_cidrs)) #type: ignore

            if not has_hooks:
                continue

            cmd_prefix = 'ip' if proto == 'v4' else 'ip -6'
            proto_cmd = f'{cmd_prefix} route %s %s %s %s'
            for addr_ in iface_addrs:
                if addr_['proto'] != proto:
                    continue

                if Validate.blank(Data.get(via, f'{proto}.addr')):
                    via[proto] = {'addr': addr_['addr'], 'cidr': addr_['cidr']}
                    self._append(f'ret._meta.hooks.post.up', {'priority': 75, 'cmd': proto_cmd % ('add', addr_['cidr'], 'dev', wg_iface)})
                    # self._append(f'ret._meta.hooks.pre.down', {'priority': 25, 'cmd': proto_cmd % ('del', addr_['cidr'], 'dev', wg_iface)})
                else:
                    routes.append(Helper.copy(addr_))
            
            via_addr = Data.get(via, f'{proto}.addr')

            proto_routes = Data.where(
                routes,
                lambda ip_: ip_['proto'] == proto,
                default = []
            )
            
            proto_route_cidrs = Helper.ip_cidr_merge(set(Data.difference(Data.pluck(proto_routes, 'cidr'), [via[proto]['cidr']])))
            
            if Validate.filled(proto_route_cidrs) and Validate.blank(via_addr):
                raise ValueError(f'Wireguard route via IP address could not be resolved for [{host}] [{iface}]')
            
            for route_cidr_ in proto_route_cidrs: #type: ignore
                self._append(f'ret._meta.hooks.post.up', {'priority': 5, 'cmd': proto_cmd % ('add', route_cidr_, 'via', via_addr)})
                # self._append(f'ret._meta.hooks.pre.down', {'priority': 25, 'cmd': proto_cmd % ('del', addr_['cidr'], 'dev', wg_iface)})

        if Validate.filled(allowed_cidrs):
            self._set(f'ret.peers.{host}.AllowedIPs', ', '.join(sorted(allowed_cidrs)))

    def _resolve_wg_iface_addresses(self, host: str, iface: str)-> list:
        ret = Data.where(
            self._template(self._(f'facts.hosts.{host}.ip.all', [])),
            lambda ip_: ip_.get('bind') == iface,
            default = [],
        )
        
        return Data.pluck(ret, '_') if Validate.filled(ret) else ret

    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'conf_file':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'host': {'required': True, 'type': 'string', 'allowed': inventory},
                    'iface': {'required': True, 'type': 'string'},
                    'vars': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                        'facts_common': {'required': True, 'type': 'string'},
                        'host_secrets': {'required': True, 'type': 'string'},
                    }}
                }},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret