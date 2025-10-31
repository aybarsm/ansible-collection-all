import re
from typing import Any, Mapping
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str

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
            'subnets': {},
            'play': Helper.play_meta(self.vars()),
            'data': Helper.json_load(self.args('config.data_path')),
        })

        inventory = self.inventory()
        for host in inventory:
            self._set(f'ret.hosts.{host}.tags', Helper.copy(self._(f'ret.data.{host}.tags', [])))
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
        
        self._set(f'ret.hosts.{host}.ethers', Helper.copy(ethers))
    
    def _resolve_host_ip_map(self, host: str)-> None:
        ret = []
        ethers = self._(f'ret.hosts.{host}.ethers', [])
        hn_sb = re.sub(r'^(.*?)(0)([1-9])-(.*?)(0)([1-9])$', '\\1\\3-\\4\\6', host)

        for ip_map in self._(f'ret.data.{host}.ip.map', []):
            entry = dict(ip_map).copy()
            if Validate.blank(entry.get('bind')):
                continue
            
            entry_ids = Str.start(str(entry.get('ids')).strip().strip('-').strip(), '-') if Validate.filled(entry.get('ids', '')) else ''
            entry['hostname'] = entry.get('id') if Validate.filled(entry.get('id')) else (host + entry_ids)
            entry['fqdn'] = entry.get('fqdn') if Validate.filled(entry.get('fqdn')) else Str.finish(entry['hostname'], f'.{self.domain(host)}')

            if host != hn_sb:
               hostname_alt = hn_sb + entry_ids
               Data.set(entry, '_alt.hostname', hostname_alt)
               Data.set(entry, '_alt.fqdn', Str.finish(hostname_alt, f'.{self.domain(host)}'))

            if Validate.filled(entry.get('mac')):
                ether = Data.first(ethers, lambda dev: dev.get('perm_macaddress', '') == entry['mac'] or dev.get('macaddress', '') == entry['mac'], {})
                entry['device'] = ether.get('device')
                # if Validate.filled(entry['device']) and Validate.blank(self._(f'ret.hosts.{host}.ethers.{entry['device']}')):
                #     self._set(f'ret.hosts.{host}.ethers.{entry['device']}', ether.copy())
            else:
                entry['device'] = None

            Data.forget(entry, 'ids')

            if Validate.filled(entry.get('cfg', [])):
                entry['cfg'] = list(set(entry['cfg']))

            self._set(f'ret.hosts.{host}.iface.{entry['bind']}', entry.copy())

            addresses = Helper.as_validated_ip_segments(
                entry.get('addr', []), 
                lambda item_: ValueError(f'Invalid IP addr [{item_['raw']}] configuration for host [{host}] ip map bind [{entry['bind']}]')
            )

            gateways = Helper.as_validated_ip_segments(
                entry.get('gw', []), 
                lambda item_: ValueError(f'Invalid gateway IP addr [{item_['raw']}] configuration for host [{host}] ip map bind [{entry['bind']}]')
            )
            
            for addr in addresses:
                proto = addr.get('proto')
                if Validate.is_truthy(entry.get('primary', False)) and Validate.blank(self._(f'ret.hosts.{host}.ip.id_{proto}')):
                    self._set(f'ret.hosts.{host}.ip.id_{proto}', addr['addr'])

                gw = Data.first(gateways, lambda gw_: gw_['proto'] == proto, default={})

                item = {
                    'host': host,
                    'proto': proto,
                    'subnet': addr['cidr'],
                    'address': addr['addr'],
                    'prefix': addr['prefix'],
                    'network': addr['net']['cidr'],
                    'gw': gw.get('addr'),
                    'pub': addr['ctrl']['pub'],
                    'primary': Validate.is_truthy(entry.get('primary', False)),
                    '_': Helper.copy(addr),
                    '_gw': gw,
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
        inventory_ip = self._('ret.ip', [])

        for id, cfg in self._('ret.data.common.services', {}).items():
            entry = cfg.copy()
            Data.forget(entry, ['v4', 'v6'])
            entry['id'] = id
            
            if Validate.blank(entry.get('host', '')):
                if Validate.blank(entry.get('addr', [])):
                    raise ValueError(f'Invalid service [{id}] configuration with missing host and addresss')

                addresses = Helper.as_validated_ip_segments(
                    entry.get('addr', []), 
                    lambda item_: ValueError(f'Invalid IP addr [{item_['raw']}] configuration for service [{entry['id']}]')
                )
                
                for addr in addresses:                    
                    proto = addr['proto']
                    if Validate.blank(entry.get(proto)):
                        entry[proto] = addr['addr']
                    
                    h_ip = Data.first(
                        inventory_ip, 
                        lambda i_ip_: Validate.filled(Data.get(i_ip_, '_.net.cidr')) and Data.get(i_ip_, '_.proto') == proto and Validate.is_supernet_of(Data.get(i_ip_, '_.net.cidr'), addr['cidr']),
                        default={}
                    )

                    entry['host'] = h_ip.get('host')
                    if Validate.filled(entry['host']):
                        break

            if Validate.blank(entry.get('host')):
                raise ValueError(f'Invalid service [{id}] configuration: could not resolve host')

            if Validate.blank(entry.get('type', '')):
                entry['type'] = re.sub(r'^([a-zA-Z]+)[\d]+$', '\\1', re.sub(rf'{service_type_regex}', '', id))
            
            entry['mac'] = entry.get('mac', Helper.random_mac(self.args('config.mac_addr_prefix'), id))
            entry['fqdn'] = str(entry.get('fqdn', Str.finish(id, Str.start(self.domain(), '.')))).strip('.')
            entry['zone'] = Str.finish(str(entry.get('zone', self.domain())).strip('.'), '.')
            entry['record'] = Str.finish(str(entry['fqdn']).strip('.'), '.')
            self._append('ret.services', entry.copy())
            self._set(f'ret.hosts.{entry['host']}.services.{entry['type']}', entry.copy())
    
    def _resolve_subnets(self)-> None:
        subnets = Helper.as_validated_ip_segments(
            self._('ret.data.common.ip.subnets', []), 
            lambda item_: ValueError(f'Invalid IP entry [{item_['raw']}] in data.common.subnets'),
        )
        
        for add in Data.pluck(self._('ret.ip', []), '_'):
            if Data.get(add, 'ctrl.pub') == True:
                prefix = '32' if add['proto'] == 'v4' else '128'
                subnets.append(Helper.ip_as_segments(f'{add['addr']}/{prefix}'))
            else:
                subnets.append(Helper.copy(add))
       
        for proto in ['v4', 'v6']:
            subnets_proto = Data.pluck(Data.where(subnets, lambda subnet_: Validate.filled(subnet_['cidr']) and subnet_['proto'] == proto), 'cidr')
            subnets_proto = list(set(Helper.ip_cidr_merge(subnets_proto))) #type: ignore
            self._append('ret.subnets.all', Helper.copy(subnets_proto), extend=True)
            self._set(f'ret.subnets.{proto}.all', Helper.copy(subnets_proto))
            
            for subnet_proto in Helper.as_validated_ip_segments(subnets_proto):
                sub_segment = 'pub' if Data.get(subnet_proto, 'ctrl.pub') == True else 'pri'
                self._append(f'ret.subnets.{proto}.{sub_segment}', subnet_proto['cidr'])
    
    def _resolve_host_vars(self, host: str)-> None:
        suffixes = self.args('config.vars.suffixes', [])
        config = self.args('config.vars.config', {})
        glue = self.args('config.vars.glue', '_')
        defaults = self.args('config.vars.defaults', {})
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
                    if var_name in defaults:
                        self._set(f'ret.hosts.{host}.vars.{var_name}', defaults[var_name])
                    continue

                ret_new = []
                if type_ == 'dict':
                    combine_args = cfg.get('combine', {})
                    combine_args['reverse'] = True
                    ret_new = Data.combine(*ret, **combine_args) #type: ignore
                elif type_ == 'list_of_dicts':
                    ret_new = Helper.copy(ret)
                    filterable = cfg.get('filter')
                    
                    if Validate.is_truthy(filterable):
                        ret = Data.reject(ret, lambda item: Validate.is_truthy(item.get('_skip')) or Validate.is_falsy(item.get('_keep')), default=[])
                    
                    if Validate.blank(ret):
                        continue

                    unique_attr = cfg.get('unique')
                    
                    if Validate.filled(unique_attr):
                        ret_new = Data.unique_by(ret_new, Helper.to_iterable(unique_attr))
                    
                    combine_attrs = cfg.get('combine_by')
                    if Validate.filled(combine_attrs):
                        ph = Helper.placeholder(mod='hashed')
                        combine_attrs = Helper.to_iterable(combine_attrs)
                        ret_iter = Helper.copy(ret_new)
                        ret_combine = {}
                        for ret_item in ret_iter:
                            combine_key = []
                            
                            for combine_attr in combine_attrs:
                                combine_key.append(Helper.to_text(Data.get(ret_item, combine_attr, ph)))
                            
                            Data.append(ret_combine, Str.to_md5('|'.join(combine_key)), ret_item)
                        
                        combine_args = cfg.get('combine', {})
                        combine_args['reverse'] = True

                        ret_new = []
                        for combine_values in ret_combine.values():
                            ret_new.append(Data.combine(*combine_values, **combine_args)) #type: ignore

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
    
    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore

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
                        'defaults': {'required': False, 'type': 'dict', 'allow_unknown': True},
                    }}
                }},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret