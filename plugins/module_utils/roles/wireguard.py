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
        self._set('conf', Helper.copy(conf))
        
        type_ = conf.get('type')
        if type_ not in ['quick', 'go']:
            raise ValueError(f'Invalid Wireguard type [{type_}] for [{host}] [{iface}]. Available: quick, go')

        self._set('type', type_)
        self._set('is_quick', type_ == 'quick')

        cmd_suffix = ' > /dev/null 2>&1 || true' if Data.get(conf, 'interface.ignore_cmd_errors') == True else ''
        self._set('cmd_suffix', cmd_suffix)

        self._set('ret', self._resolve_wg_peer_conf(host, iface))
        for peer_host, peer_iface in conf.get('peers', {}).items():
            if peer_host == host:
                continue
            peer_conf = self._resolve_wg_peer_conf(peer_host, peer_iface)
            self._set(f'ret.peers.{Data.get(peer_conf, '_meta.host')}', peer_conf)

        return self._('ret', {}).copy()

    def _resolve_wg_peer_conf(self, host: str, iface: str)-> dict:
        if host == self._('host'):
            conf = self._('conf', {})
        else:
            conf = Data.combine(self._('conf_group', {}), self._template(self._(f'facts.hosts.{host}.iface.{iface}', {})), recursive=True)
        
        conf = Fluent(conf)
        type_ = self._('type', 'quick')
        is_quick = self._('is_quick', True)
        is_peer = host != self.args('config.host')
        cmd_suffix = self._('cmd_suffix', '')
        auth = self._template(self._(f'secrets.{host}.{iface}', {}))
        iface_addr = []
        via_addr = []
        routes_addr = []
        allowed_addr = []
        
        ret = Fluent({
            '_meta': {
                'host': host,
            }
        })

        ret.set('interface.PrivateKey', auth.get('pri', ''))
        ret.set('peer.PublicKey', auth.get('pub', ''))

        if conf.filled('interface.ep.port'):
            ep_port = str(conf.get('interface.ep.port'))
            ret.set('interface.ListenPort', ep_port)
            ep_addr = {}
            
            if conf.filled('interface.ep.addr'):
                ep_addr = Helper.ip_as_segments(conf.get('interface.ep.addr'))
                if Data.get(ep_addr, 'ctrl.valid') != True:
                    raise ValueError(f'Invalid Wireguard endpoint address [{ep_addr['raw']}] for [{host}] [{iface}]')
            elif conf.filled('interface.ep.iface'):
                ep_proto = conf.get('interface.ep.proto')
                if ep_proto not in ['v4', 'v6']:
                    raise ValueError(f'Invalid Wireguard endpoint address proto [{ep_proto}] for [{host}] [{iface}]. Available: v4, v6')
                
                ep_iface = conf.get('interface.ep.iface')

                ep_addr = Data.first(
                    self._template(self._(f'facts.hosts.{host}.ip.all', [])), 
                    lambda ip_: ip_['host'] == host and ip_['proto'] == ep_proto and ip_['bind'] == ep_iface, 
                    default={}
                )

                if Validate.blank(ep_addr):
                    raise ValueError(f'Wireguard endpoint address iface [{ep_iface}] could not be resolved with proto [{ep_proto}] for [{host}] [{iface}]')

            if Validate.filled(Data.get(ep_addr, '_.addr')):
                ret.set('peer.Endpoint', f'{Data.get(ep_addr, '_.addr')}:{ep_port}')
        
        if is_quick and conf.filled('interface.table'):
            ret.set('interface.Table', conf.get('interface.table'))
        
        if conf.filled('peer.keepalive'):
            ret.set('peer.PersistentKeepalive', str(conf.get('peer.keepalive')))

        if conf.filled('addr'):
            iface_addr = Data.where(
                self._template(self._(f'facts.hosts.{host}.ip.all', [])),
                lambda ip_: ip_['host'] == host and ip_['bind'] == iface, 
                default=[]
            )

            iface_cidrs = Data.pluck(iface_addr, '_.cidr')
            if is_quick:
                ret.set('interface.Address', ', '.join(iface_cidrs))
            else:
                ret.append('interface._cmd', Data.map(iface_cidrs, lambda cidr_: f'ip add {cidr_} dev {iface}{cmd_suffix}'), extend=True)

            iface_addr = Data.pluck(iface_addr, '_')
        elif conf.filled('routing.via.addr'):
            via_addr = Helper.as_validated_ip_segments(
                Helper.to_iterable(conf.get('routing.via.addr', [])),
                lambda item_: ValueError(f'Invalid Wireguard via IP address entry [{item_['raw']}] for [{host}] [{iface}]'),
            )
        elif conf.filled('routing.via.iface'):
            via_iface = conf.get('routing.via.iface')

            via_addr = Data.where(
                self._template(self._(f'facts.hosts.{host}.ip.all', [])),
                lambda ip_: ip_['host'] == host and ip_['bind'] == via_iface,
                default=[]
            )

            if Validate.blank(via_addr):
                raise ValueError(f'Wireguard via address iface [{via_iface}] could not be resolved for [{host}] [{iface}]')
            
            via_addr = Data.pluck(via_addr, '_')
        
        routes_addr = Helper.first_filled(
            conf.get('routing.routes', []), 
            self._template(self._(f'facts.data.{host}.ip.subnets', {}))
        )
        
        if Validate.filled(routes_addr):
            routes_addr = Helper.as_validated_ip_segments(
                routes_addr,
                lambda item_: ValueError(f'Invalid Wireguard routed IP address entry [{item_['raw']}] for [{host}] [{iface}]'),
            )

        for proto in ['v4', 'v6']:
            proto_via_addr = ''
            proto_via_cidr = ''
            cmd_prefix = 'ip' if proto == 'v4' else 'ip -6'

            for addr in (iface_addr + via_addr):
                if addr['proto'] == proto and ret.blank(proto_via_addr):
                    proto_via_addr = addr['addr']
                    proto_via_cidr = addr['cidr']
                else:
                    routes_addr.insert(0, Helper.copy(addr))
            
            proto_routes = Data.pluck(Data.where(
                routes_addr,
                lambda route_: route_['proto'] == proto and route_['cidr'] != proto_via_cidr
            ), 'cidr')
            
            proto_allowed = [entry_ for entry_ in set([proto_via_cidr] + proto_routes) if Validate.filled(entry_)]
            if Validate.filled(proto_allowed):
                allowed_addr.extend(proto_allowed)

            if is_peer and Validate.filled(proto_via_cidr):
                proto_cmd = f'{cmd_prefix} route %s %s %s %s{cmd_suffix}'
                if is_quick and conf.get('interface.table') == 'off':
                    self._prepend('ret.interface.PostUp', proto_cmd % ('add', proto_via_cidr, 'dev', iface))
                    self._prepend('ret.interface.PreDown', proto_cmd % ('del', proto_via_cidr, 'dev', iface))
                    for proto_route in proto_routes:
                        self._append('ret.interface.PostUp', proto_cmd % ('add', proto_route, 'via', proto_via_addr))
                        self._append('ret.interface.PreDown', proto_cmd % ('del', proto_route, 'via', proto_via_addr))
                elif type_ == 'go':
                    self._prepend('ret.interface._cmd', proto_cmd % ('add', proto_via_cidr, 'dev', iface))
                    for proto_route in proto_routes:
                        self._append('ret.interface._cmd', proto_cmd % ('add', proto_route, 'via', proto_via_addr))
        
        if Validate.filled(allowed_addr):
            allowed_addr = [entry_ for entry_ in set(allowed_addr) if Validate.filled(entry_)]
            ret.append('peer.AllowedIPs', allowed_addr, extend=True, unique=True, sort=True)
        
        if not is_peer:
            for action in ['PreUp', 'PostUp', 'PreDown', 'PostDown']:
                if conf.filled(action):
                    ret.append(f'interface.{action}', Helper.to_iterable(conf.get(action)), extend=True)
                
                # if ret.filled(f'interface.{action}'):
                #     ret.set(f'interface.{action}', list(sorted(ret.get(f'interface.{action}', []))))

        return ret.all()
    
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