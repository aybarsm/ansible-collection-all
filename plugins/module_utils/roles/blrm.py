import re
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent

class Blrm(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        self._module = None
    
    def get_result(self, module = None):
        self._module = module

        if self.is_op('facts_common'):
            return self.facts_common()
        elif self.is_op('facts_host'):
            return self.facts_host()
        else:
            return {}
    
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
        
        self._resolve_services()
        self._resolve_subnets()

        return self._('ret', {}).copy()

    def facts_host(self):
        host = self.args('config.host')
        var_facts_common = self.args('config.vars.facts_common')

        self._set('ret', Helper.first_filled(self.host_vars(host, var_facts_common, {}), self.vars(var_facts_common, {}), default={}))
        
        if Validate.blank(self._('ret', {})):
            raise ValueError('Could not resolve common facts')
        
        self._resolve_host_vars(self.args('config.host'))

        ret = {
            'vars': self._(f'ret.hosts.{host}.vars', {}).copy(),
        }

        return ret.copy()
    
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

            if Validate.filled(entry.get('cfg', [])):
                entry['cfg'] = list(set(entry['cfg']))

            self._set(f'ret.hosts.{host}.iface.{entry['bind']}', entry.copy())
            
            for addr in entry.get('addr', []):
                subnet = Helper.ipaddr(addr, 'address/prefix')
                address = Helper.ipaddr(subnet, 'address')

                if not Validate.is_ip(address):
                    raise ValueError(f'Invalid IP [{address}] address.')
                
                proto = 'v4' if Validate.is_ip_v4(address) else 'v6'
                if Validate.is_truthy(entry.get('primary', False)) and Validate.blank(self._(f'ret.hosts.{host}.ip.id_{proto}')):
                    self._set(f'ret.hosts.{host}.ip.id_{proto}', address)

                item = {
                    'proto': proto,
                    'subnet': subnet,
                    'address': address,
                    'prefix': Helper.ipaddr(subnet, 'prefix'),
                    'network': Helper.ipaddr(subnet, 'network'),
                    'gw': Data.first(entry.get('gw', []), lambda ip: (proto == 'v4' and Validate.is_ip_v4(ip)) or (proto == 'v6' and Validate.is_ip_v6(ip))),
                    'pub': Validate.is_ip_public(address),
                    'primary': Validate.is_truthy(entry.get('primary', False)),
                }
                
                item = Data.combine(entry.copy(), item, recursive=True)
                Data.forget(item, 'addr')
                
                ret.append(item.copy())
        
        if Validate.filled(ret):
            self._append('ret.ip', ret, extend=True)
            self._set(f'ret.hosts.{host}.ip.all', ret)
    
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
            self._set(f'ret.hosts.{service['host']}.services.{service['type']}', service.copy())
    
    def _resolve_subnets(self)-> None:
        subnets = self._('ret.data.common.ip.subnets', [])
        add = Data.pluck(self._('ret.ip', []), 'subnet')

        for host in self.inventory():
            host_subnets = self._(f'ret.data.{host}.ip.subnets', [])
            if Validate.filled(host_subnets):
                add.extend(host_subnets)
        
        for subnet in Helper.subnets_collapse(set(add)):
            addr = Str.before(subnet, '/')
            is_v4 = Validate.is_ip_v4(addr)
            if Validate.is_ip_public(addr):
                subnet = addr + ('/32' if is_v4 else '/128')
            else:
                subnet = Helper.ipaddr(subnet, 'network/prefix')
            
            subnets.append(subnet)
        
        self._set('ret.subnets', list(sorted(Helper.subnets_collapse(set(subnets)))))
    
    def _resolve_host_vars(self, host: str)-> None:
        suffixes = self.args('config.vars.suffixes', [])
        config = self.args('config.vars.config', {})
        glue = self.args('config.vars.glue', '_')
        templar = self._module._templar #type: ignore

        if Validate.blank(suffixes) or Validate.blank(config):
            return
        
        for cfg in config:
            type_ = cfg.get('type', '')

            if type_ not in ['list', 'dict', 'list_of_dicts', 'bool']:
                raise ValueError(f'Invalid var config type [{type_}] for [{', '.join(Helper.to_iterable(cfg.get('name')))}]')

            for var_name in Helper.to_iterable(cfg.get('name', [])):
                if Validate.blank(var_name):
                    raise ValueError(f'Blank var name')
                
                ret = []
                if type_ in ['list', 'list_of_dicts']:
                    default_ = []
                elif type_ == 'dict':
                    default_ = {}
                else:
                    default_ = None
                
                for suffix in suffixes:
                    var_name_suffix = f'{var_name}{glue}{suffix}'
                    val = Helper.first_filled(self.host_vars(host, var_name_suffix), self.vars(var_name_suffix), default_)

                    if Validate.blank(val):
                        continue
                    
                    val = templar.template(val)
                    
                    if suffix == 'cli':
                        val = Helper.to_text(val, strip_quotes=True)
                        val = Helper.to_safe_json(val) if type_ != 'bool' else val

                    if type_ == 'bool':
                        val = True if Validate.is_truthy(val) else (False if Validate.is_falsy(val) else None)
                    
                    if type_ in ['list', 'list_of_dicts']:
                        val = Helper.to_iterable(val)

                    if type_ in ['bool', 'dict']:
                        ret.append(val) #type: ignore
                    else:
                        ret.extend(val) #type: ignore
                
                if Validate.blank(ret):
                    continue
                
                ret_new = []
                if type_ == 'dict':
                    combine_args = cfg.get('combine', {})
                    combine_args['reverse'] = True
                    ret_new = Data.combine(*ret, **combine_args) #type: ignore
                elif type_ == 'list_of_dicts':
                    filterable = cfg.get('filter')
                    
                    if Validate.is_truthy(filterable):
                        ret = Data.reject(ret, lambda item: Validate.is_truthy(item.get('_skip')) or Validate.is_falsy(item.get('_keep')), default=[])
                    
                    if Validate.blank(ret):
                        continue

                    unique_attr = cfg.get('unique')
                    
                    if Validate.filled(unique_attr):
                        ret_new = Data.unique_by(ret, Helper.to_iterable(unique_attr))
                    
                elif type_ == 'bool':
                    ret_new = Helper.first_filled(*ret, default=None)                    
                    if ret_new == None:
                        continue
                elif type_ == 'list':
                    is_unique = cfg.get('unique')
                    if Validate.is_truthy(is_unique):
                        ret_new = list(set(ret))
                    else:
                        ret_new = Helper.copy(ret)

                self._set(f'ret.hosts.{host}.vars.{var_name}', ret_new)

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'facts_common':
            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'data_path': {'required': True, 'type': 'string', 'file_exists': True},
                    'mac_addr_prefix': {'required': True, 'type': 'string'},
                }},
            }
        elif op == 'facts_host':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'host': {'required': True, 'type': 'string', 'allowed': inventory},
                    'vars': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                        'facts_common': {'required': True, 'type': 'string'},
                        'suffixes': {'required': False, 'type': 'list', 'schema': {'type': 'string'}, 'default': ['cli', 'host', 'group', 'all', 'data']},
                        'config': {'required': False, 'type': 'list', 'schema': {'type': 'dict', 'allow_unknown': True}},
                        'glue': {'required': False, 'type': 'string', 'default': '_'},
                    }}
                }},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret