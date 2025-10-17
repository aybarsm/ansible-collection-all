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
        conf = self._resolve_wg_conf(self.args('config.host'), self.args('config.iface'))

        return conf
    
    # def _resolve_wg_peers(self, conf: dict)-> dict:
    #     peers = conf.pop('peers', {})
    #     conf['peers'] = []
        
    #     if Validate.blank(peers):
    #         return conf
        
    #     for host, iface in peers.items():
    #         if host == conf.get('host'):
    #             continue

    #         peer_conf = self._template(self.vars(f'blrm__facts.hosts.{host}.iface.{iface}', {}))
    #         peer_conf['host'] = host
    #         peer_ep_addr = Helper.ip_as_addr(self._template(peer_conf.get('ep', '')))
    #         peer_ep_port = str(self._template(Helper.first_filled(peer_conf.get('port'), Data.get(conf, '_info.group.port'), 51820)))
    #         peer_addr = self._template(peer_conf.get('addr', []))
            
    #         # First lets check if iface has addresses which will be the via addresses
    #         peer_via = self._template(peer_conf.get('via', ''))
    #         peer_via_addr = Data.where(Data.map(peer_addr, lambda subnet: Helper.ip_as_addr(subnet, from_network=False)), lambda addr: Validate.is_ip(addr), default=[])
            
    #         # Then check if iface has particular via addresses
    #         if Validate.blank(peer_via_addr):
    #             peer_via_addr = Data.where(Data.map(peer_via, lambda subnet: Helper.ip_as_addr(subnet, from_network=False)), lambda addr: Validate.is_ip(addr), default=[])
            
    #         # Then check if iface has particular iface linked to via addresses
    #         if Validate.blank(peer_via_addr) and Validate.filled(peer_via) and Validate.is_string(peer_via):
    #             peer_via_addr = self._template(self.vars(f'blrm__facts.hosts.{host}.iface.{peer_via}.addr', []))
    #             peer_via_addr = Data.where(Data.map(peer_via, lambda subnet: Helper.ip_as_addr(subnet, from_network=False)), lambda addr: Validate.is_ip(addr), default=[])
    #         else:
    #             peer_via_addr = []

    #         peer_conf['via'] = {'v4': None, 'v6': None}
    #         for via_addr in peer_via_addr:
    #             proto = 'v4' if Validate.is_ip_v4(via_addr) else 'v6'
    #             if Validate.blank(peer_conf['via'].get(proto)):
    #                 peer_conf['via'][proto] = via_addr
            


    #     return Helper.copy(conf)

    def _resolve_wg_conf(self, host, iface)-> dict:
        conf_iface = self._template(self.vars(f'blrm__facts.hosts.{host}.iface.{iface}', {}))
        group = conf_iface.get('group', '')
        conf_group = self._template(self.vars(f'blrm__facts.data.common.network.wg.{group}', {})) if Validate.filled(group) else {}
        conf = Data.combine(conf_group, conf_iface, recursive=True)

        ep_addr = Helper.ip_as_addr(self._template(conf.get('ep', '')), from_network=False)
        ep_port = str(self._template(conf.get('port', '51820')))

        # addr = self._template(conf.get('addr', []))
        # addr = list(Data.only_with(Data.map(addr, lambda subnet_: Helper.ip_as_subnet(subnet_, default=None)), filled=True))

        # via = self._template(conf.get('via', ''))
        # # First lets check if iface has addresses which will be the via addresses
        # via_addr = Data.map(addr, lambda subnet_: Helper.ip_as_addr(subnet_)) if Validate.filled(addr) else []

        # # Then check if iface has particular via addresses
        # if Validate.blank(via_addr):
        #     via_addr = list(Data.only_with(Data.map(via, lambda subnet_: Helper.ip_as_addr(subnet_, default=None)), filled=True))
        
        # # Then check if iface has particular iface linked to via addresses
        # if Validate.blank(via_addr) and Validate.filled(via) and Validate.is_string(via):
        #     via_iface_addr = self._template(self.vars(f'blrm__facts.hosts.{host}.iface.{via}.addr', []))
        #     via_addr = list(Data.only_with(Data.map(via_iface_addr, lambda subnet_: Helper.ip_as_addr(subnet_, default=None)), filled=True))
        # else:
        #     via_addr = []
        
        # via = {'v4': None, 'v6': None}
        # for addr_ in via_addr:
        #     proto = 'v4' if Validate.is_ip_v4(addr_) else 'v6'
        #     if Validate.blank(via.get(proto)):
        #         via[proto] = addr_ #type: ignore
        
        # # routes = Helper.subnets_collapse(conf.get('routes', []))

        # conf_add = {
        #     'host': host,
        #     'iface': iface,
        #     'addr': Helper.copy(addr),
        #     'ep': f'{ep_addr}:{ep_port}' if Validate.filled(ep_addr) and Validate.filled(ep_addr) else None,
        #     'via': Helper.copy(via),
        # }
        conf_add = {}

        return Data.combine(conf, conf_add, recursive=True)
    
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
                }},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret