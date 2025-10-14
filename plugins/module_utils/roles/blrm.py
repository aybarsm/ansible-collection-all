import re
from typing import Any, Mapping
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent

class Blrm(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
    
    def facts_common(self):
        self._set('ret', {
            'hosts': {}, 
            'ip': [], 
            'services': [],
            'subnets': [],
            'play': Helper.play_meta(self.vars()),
            'data': Helper.json_load(self.args('config.data_path')),
        })

        inventory = self.inventory()
        for host in inventory:
            self._resolve_host_ethers(host)
            self._resolve_host_ip_map(host)
            # self._resolve_host_vars(host)
        
        self._resolve_services()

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
    
    def _resolve_services(self)-> None:
        group_names = Data.reject(list(self.vars('groups', {}).keys()), lambda group_name: group_name in ['all', 'ungrouped'] or str(group_name).startswith('_'))        
        service_type_regex = '^([' + '|'.join(map(lambda group_name: re.escape(group_name), group_names)) + ']+\\-)'

        for id, cfg in self._('ret.data.common.services', {}).items():
            service = cfg.copy()
            Data.forget(service, ['v4', 'v6'])
            service['id'] = id
            
            if Validate.blank(service.get('host', '')):
                if Validate.blank(service.get('addr', [])):
                    raise ValueError(f'Invalid service [{id}] configuration with missing host and addresss')

                inventory = self.inventory()
                for addr in service.get('addr', []):
                    addr = Str.before(addr, '/')
                    
                    if addr in ['0.0.0.0', '::']:
                        continue
                    
                    is_v4 = Validate.is_ip_v4(addr)
                    proto = 'v4' if is_v4 else 'v6'
                    
                    if Validate.blank(service.get(proto)):
                        service[proto] = addr
                    
                    subnet = addr + '/' + ('32' if is_v4 else '128')
                    
                    for inventory_host in inventory:
                        host_subnets = self._(f'ret.data.{inventory_host}.ip.subnets', [])
                        if Validate.blank(host_subnets):
                            continue
                        
                        host_service = Data.first(host_subnets, lambda host_subnet: Validate.is_supernet_of(host_subnet, subnet))
                        if Validate.filled(host_service):
                            service['host'] = inventory_host
                            break

            if Validate.blank(service.get('host', '')):
                raise ValueError('Invalid service [{id}] configuration: could not resolve host')

            if Validate.blank(service.get('type', '')):
                service['type'] = re.sub(r'^([a-zA-Z]+)[\d]+$', '\\1', re.sub(rf'{service_type_regex}', '', id))
            
            service['v4'] = service.get('v4', Data.first(service.get('addr', []), lambda ip: Validate.is_ip_v4(Str.before(ip, '/'))))
            service['v6'] = service.get('v6', Data.first(service.get('addr', []), lambda ip: Validate.is_ip_v6(Str.before(ip, '/'))))
            service['mac'] = service.get('mac', Helper.random_mac(self.args('config.mac_addr_prefix'), id))
            service['fqdn'] = str(service.get('fqdn', Str.finish(id, Str.start(self.domain(), '.')))).strip('.')
            service['zone'] = Str.finish(str(service.get('zone', self.domain())).strip('.'), '.')
            service['record'] = Str.finish(str(service['fqdn']).strip('.'), '.')
            self._append('ret.services', service.copy())
    
    def _resolve_host_vars(self, host: str)-> None:
        suffixes = self.args('vars_suffixes', [])
        config = self.args('vars_config', {})
        
        if Validate.blank(suffixes) or Validate.blank(config):
            return
        
        ph = self._('ret.play.placeholder')
        
        for cfg in config:
            type_ = cfg.get('type', '')

            if type_ not in ['list', 'dict', 'list_of_dicts', 'bool']:
                raise ValueError(f'Invalid var config type [{type_}]')
            
            ret = None
            default_ = None
            if type_ in ['list', 'list_of_dicts']:
                default_ = []
                ret = []
            elif type_ == 'dict':
                default_ = {}
                ret = []

            for var_name in Helper.to_iterable(cfg.get('name', [])):
                if Validate.blank(var_name):
                    raise ValueError(f'Blank var name')
                
                for suffix in suffixes:
                    val = Helper.first_filled(self.host_vars(var_name), self.vars(var_name), default_)
                    
                    if Validate.blank(val):
                        continue

                    if suffix == 'cli':
                        val = val if Validate.is_mapping(val) or Validate.is_sequence(val) else Helper.to_text(val)
                        val = Helper.to_safe_json(val) if type_ != 'bool' else val
                        
                    if type_ == 'bool':
                        ret = True if Validate.is_truthy(val) else (False if Validate.is_falsy(val) else ret)
                        break
                    
                    if type_ == 'dict':
                        ret.append(val) #type: ignore
                    else:
                        ret.extend(val) #type: ignore
                
                self._set(f'ret.hosts.{host}.vars.{var_name}', ret)

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'facts_common':
            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'data_path': {'required': True, 'type': 'string', 'file_exists': True},
                    'mac_addr_prefix': {'required': True, 'type': 'string'},
                }},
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