from typing import Any, Mapping
from ansible import inventory
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent

class Blrm(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
    
    def facts(self):
        self._set('ret', {
            'hosts': {}, 
            'ip': [], 
            'services': {'mapped': {}, 'listed': []}, 
            'subnets': [],
            'play': Helper.play_meta(self.vars()),
            'data': Helper.json_load(self.args('data_path')),
        })

        inventory = self.inventory()
        for host in inventory:
            self._resolve_host_ethers(host)
            self._resolve_host_ip_map(host)

        # self._forget('ret._meta')
        # self._set('ret.data', self._('data', {}).copy())
        # self._forget('ret.data')

        return self._('ret', {}).copy()
    
    def _resolve_host_ethers(self, host: str)-> None:
        ethers = []
        
        ifaces = self.host_ansible_facts(host, 'interfaces', [])
        if Validate.filled(ifaces):
            ethers = Data.where(self.host_ansible_facts(host, '', {}), lambda item, key: key in ifaces and Validate.is_mapping(item) and Validate.filled(item.get('device')) and item.get('type') == 'ether', {})
            ethers = list(dict(ethers).values())
        
        self._set(f'hosts.{host}.ethers', ethers)
    
    def _resolve_host_ip_map(self, host: str)-> None:
        ret = []
        ethers = self._(f'hosts.{host}.ethers', [])
        # Helper.dump(ethers)

        for ip_map in self._(f'ret.data.{host}.ip.map', []):
            entry = dict(ip_map).copy()
            if Validate.blank(entry.get('bind')):
                continue

            entry['hostname'] = entry.get('id') if Validate.filled(entry.get('id')) else (host + entry.get('ids', ''))
            entry['fqdn'] = entry.get('fqdn') if Validate.filled(entry.get('fqdn')) else Str.finish(entry['hostname'], f'.{self.domain(host)}')

            if Validate.filled(entry.get('mac')):
                ether = Data.first(ethers, lambda dev: dev.get('perm_macaddress', '') == entry['mac'] or dev.get('macaddress', '') == entry['mac'], {})
                entry['device'] = ether.get('device')
                if Validate.filled(entry['device']) and Validate.blank(self._(f'ret.hosts.{host}.ethers.{entry['device']}')):
                    self._set(f'ret.hosts.{host}.ethers.{entry['device']}', ether.copy())
            else:
                entry['device'] = None

            Data.forget(entry, 'ids')
            self._set(f'ret.hosts.{host}.iface.{entry['bind']}', entry.copy())
            
            for addr in entry.get('addr', []):
                subnet = Helper.ipaddr(addr, 'address/prefix')
                address = Helper.ipaddr(subnet, 'address')

                if not Validate.is_ip(address):
                    raise ValueError(f'Invalid IP [{address}] address.')
                
                proto = 'v4' if Validate.is_ip_v4(address) else 'v6'
                if entry.get('primary', False) == True and Validate.blank(self._(f'ret.hosts.{host}.ip.id_{proto}')):
                    self._set(f'ret.hosts.{host}.ip.id_{proto}', address)

                item = {
                    'proto': proto,
                    'subnet': subnet,
                    'address': address,
                    'prefix': Helper.ipaddr(subnet, 'prefix'),
                    'network': Helper.ipaddr(subnet, 'network'),
                    'gw': Data.first(entry.get('gw', []), lambda ip: (proto == 'v4' and Validate.is_ip_v4(ip)) or (proto == 'v6' and Validate.is_ip_v6(ip))),
                    'pub': Validate.is_ip_public(address),
                    'primary': entry.get('primary', False) == True,
                }

                # self._append(f'ret.hosts.{host}.iface.{entry['bind']}.ip', item.copy())
                
                item = Data.combine(entry.copy(), item, recursive=True)
                Data.forget(item, 'addr')
                
                ret.append(item.copy())
        
        if Validate.filled(ret):
            self._append('ret.ip', ret, extend=True)
            self._set(f'ret.hosts.{host}.ip.all', ret)
        
        # if entry.filled('mac') and Validate.filled():
        #     device = Data.

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'facts':
            ret = {
                'data_path': {'required': True, 'type': 'string', 'file_exists': True},
                # 'tags': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                #     'run': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                #     'skip': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                # }},
                # 'vars': {
                #     'required': False,
                #     'type': 'dict',
                #     'default': {},
                #     'schema': {
                #         'container': {'required': False, 'type': 'string', 'default': 'docker__container'},
                #         'network': {'required': False, 'type': 'string', 'default': 'docker__network'},
                #         'filters': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                #             'container': {'required': False, 'type': 'string', 'default': 'docker__filter_container'},
                #             'network': {'required': False, 'type': 'string', 'default': 'docker__filter_network'},
                #         }},
                #     }
                # },
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret