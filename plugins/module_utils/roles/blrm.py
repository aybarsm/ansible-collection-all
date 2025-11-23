import typing as T
import re
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Factory, Str, Utils, Validate
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.fluent import Fluent

class Blrm(RoleManager):
    def facts_common(self) -> None:
        self.ret = Fluent({
            'hosts': {}, 
            'ip': [], 
            'services': [],
            'subnets': {},
            'play': Factory.play_meta(self.vars.all()),
            'data': Utils.json_load(self.args.get('config.data_path')),
        })

        for host in self.inventory():
            self.ret.set(
                f'ret.hosts.{host}.tags',
                self.ret.get(f'data.{host}.tags', []),
            )
            self._resolve_host_ethers(host)
            self._resolve_host_ip_map(host)
        
        self._resolve_services()
        self._resolve_subnets()

    def facts_host(self) -> None:
        self._resolve_host_vars()
    
    def _resolve_host_ethers(self, host: str)-> None:
        ethers = []
        
        ifaces = self.host_ansible_facts(host, 'interfaces', [])
        if Validate.filled(ifaces):
            for key_, fact in self.host_ansible_facts(host, '', {}).items():
                if key_ not in ifaces or not Validate.is_mapping(fact):
                    continue

                if Validate.blank(fact.get('device')) or fact.get('type') != 'ether':
                    continue

                ethers.append(fact)
        
        self.ret.set(f'hosts.{host}.ethers', ethers)
    
    def _resolve_host_ip_map(self, host: str)-> None:
        ret = []
        ethers = self.ret.get(f'hosts.{host}.ethers', [])
        hn_sb = re.sub(r'^(.*?)(0)([1-9])-(.*?)(0)([1-9])$', '\\1\\3-\\4\\6', host)

        for ip_map in self.ret.get(f'data.{host}.ip.map', []):
            entry = dict(ip_map).copy()
            if Validate.blank(entry.get('bind')):
                continue
            
            entry_ids = Str.start(str(entry.get('ids')).strip().strip('-').strip(), '-') if Validate.filled(entry.get('ids', '')) else ''
            entry['hostname'] = entry.get('id', '') if Validate.filled(entry.get('id', '')) else (host + entry_ids)
            entry['fqdn'] = entry.get('fqdn', '') if Validate.filled(entry.get('fqdn', '')) else Str.finish(entry['hostname'], f'.{self.domain(host)}')

            if host != hn_sb:
               hostname_alt = hn_sb + entry_ids
               Data.set_(entry, '_alt.hostname', hostname_alt)
               Data.set_(entry, '_alt.fqdn', Str.finish(hostname_alt, f'.{self.domain(host)}'))

            if Validate.filled(entry.get('mac')):
                ether = Data.first(ethers, lambda dev: dev.get('perm_macaddress', '') == entry['mac'] or dev.get('macaddress', '') == entry['mac'], {})
                entry['device'] = ether.get('device')
                # if Validate.filled(entry['device']) and Validate.blank(self.ret.get(f'hosts.{host}.ethers.{entry['device']}')):
                #     self.ret.set(f'hosts.{host}.ethers.{entry['device']}', ether.copy())
            else:
                entry['device'] = None

            Data.forget(entry, 'ids')

            if Validate.filled(entry.get('cfg', [])):
                entry['cfg'] = list(set(entry['cfg']))

            self.ret.set(f'hosts.{host}.iface.{entry['bind']}', entry.copy())

            addresses = Convert.as_ip_segments_validated(
                entry.get('addr', []), 
                lambda item_: ValueError(f'Invalid IP addr [{item_['raw']}] configuration for host [{host}] ip map bind [{entry['bind']}]')
            )

            gateways = Convert.as_ip_segments_validated(
                entry.get('gw', []), 
                lambda item_: ValueError(f'Invalid gateway IP addr [{item_['raw']}] configuration for host [{host}] ip map bind [{entry['bind']}]')
            )
            
            for addr in addresses:
                proto = addr.get('proto')
                if Validate.is_truthy(entry.get('primary', False)) and Validate.blank(self.ret.get(f'hosts.{host}.ip.id_{proto}')):
                    self.ret.set(f'hosts.{host}.ip.id_{proto}', addr['addr'])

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
                    '_': addr,
                    '_gw': gw,
                }
                
                item = Data.combine(entry.copy(), item, recursive=True)
                Data.forget(item, 'addr')
                
                ret.append(item.copy())
        
        if Validate.filled(ret):
            self.ret.append('.ip', ret, extend=True)
            self.ret.set(f'hosts.{host}.ip.all', ret)
    
    def _resolve_services(self)-> None:
        group_names = Data.reject(list(self.vars.get('groups', {}).keys()), lambda group_name: group_name in ['all', 'ungrouped'] or str(group_name).startswith('_'))        
        service_type_regex = '^([' + '|'.join(map(lambda group_name: re.escape(group_name), group_names)) + ']+\\-)'
        inventory_ip = self.ret.get('ip', [])

        for id, cfg in self.ret.get('data.common.services', {}).items():
            entry = cfg.copy()
            Data.forget(entry, *['v4', 'v6'])
            entry['id'] = id
            
            if Validate.blank(entry.get('host', '')):
                if Validate.blank(entry.get('addr', [])):
                    raise ValueError(f'Invalid service [{id}] configuration with missing host and addresss')

                addresses = Convert.as_ip_segments_validated(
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
            
            entry['mac'] = entry.get('mac', Factory.net_random_mac(self.args.get('config.mac_addr_prefix'), id))
            entry['fqdn'] = str(entry.get('fqdn', Str.finish(id, Str.start(self.domain(), '.')))).strip('.')
            entry['zone'] = Str.finish(str(entry.get('zone', self.domain())).strip('.'), '.')
            entry['record'] = Str.finish(str(entry['fqdn']).strip('.'), '.')
            self.ret.append('.services', entry.copy())
            self.ret.set(f'hosts.{entry['host']}.services.{entry['type']}', entry.copy())
    
    def _resolve_subnets(self)-> None:
        subnets = Convert.as_ip_segments_validated(
            self.ret.get('data.common.ip.subnets', []), 
            lambda item_: ValueError(f'Invalid IP entry [{item_['raw']}] in data.common.subnets'),
        )
        
        for add in Data.pluck(self.ret.get('ip', []), '_'):
            if Data.get(add, 'ctrl.pub') == True:
                prefix = '32' if add['proto'] == 'v4' else '128'
                subnets.append(Convert.as_ip_segments(f'{add['addr']}/{prefix}'))
            else:
                subnets.append(add)
       
        for proto in ['v4', 'v6']:
            subnets_proto = Data.pluck(Data.where(subnets, lambda subnet_: Validate.filled(subnet_['cidr']) and subnet_['proto'] == proto), 'cidr')
            subnets_proto = list(set(Convert.as_ip_merged_cidrs(subnets_proto))) #type: ignore
            self.ret.append('.subnets.all', subnets_proto, extend=True)
            self.ret.set(f'subnets.{proto}.all', subnets_proto)
            
            for subnet_proto in Convert.as_ip_segments_validated(subnets_proto):
                sub_segment = 'pub' if Data.get(subnet_proto, 'ctrl.pub') == True else 'pri'
                self.ret.append(f'subnets.{proto}.{sub_segment}', subnet_proto['cidr'])
    
    def _resolve_host_vars(self)-> None:
        host = self.host()
        vars = self.host_var_default(host, 'blrm__vars', [])
        glue = self.host_var_default(host, 'blrm__var_glue', [])
        suffixes = self.host_var_default(host, 'blrm__var_suffixes', ['cli', 'host', 'group', 'all', 'data'])
        defaults = self.host_var_default(host, 'blrm__var_defaults', {})

        if Validate.blank(suffixes) or Validate.blank(vars):
            return
        
        for cfg in vars:
            type_ = cfg.get('type', '')

            if type_ not in ['list', 'dict', 'list_of_dicts', 'bool']:
                raise ValueError(f'Invalid var config type [{type_}] for [{', '.join(Convert.to_iterable(cfg.get('name')))}]')

            for var_name in Convert.to_iterable(cfg.get('name', [])):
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
                    val = self.host_var_default(host, var_name_suffix, default_)

                    if Validate.blank(val):
                        continue

                    val = self._template(val)
                    
                    if suffix == 'cli':
                        val = Convert.to_text(val, strip_quotes=True)
                        val = Convert.to_safe_json(val) if type_ != 'bool' else val

                    if type_ == 'bool':
                        val = True if Validate.is_truthy(val) else (False if Validate.is_falsy(val) else None)
                    
                    if type_ in ['list', 'list_of_dicts']:
                        val = Convert.to_iterable(val)

                    if type_ in ['bool', 'dict']:
                        ret.append(val) #type: ignore
                    else:
                        ret.extend(val) #type: ignore
                
                if Validate.blank(ret):
                    if var_name in defaults:
                        self.ret.set(f'vars.{var_name}', defaults[var_name])
                    continue

                ret_new = []
                if type_ == 'dict':
                    combine_args = cfg.get('combine', {})
                    combine_args['reverse'] = True
                    ret_new = Data.combine(*ret, **combine_args) #type: ignore
                elif type_ == 'list_of_dicts':
                    ret_new = ret
                    filterable = cfg.get('filter')
                    
                    if Validate.is_truthy(filterable):
                        ret = Data.reject(ret, lambda item: Validate.is_truthy(item.get('_skip')) or Validate.is_falsy(item.get('_keep')), default=[])
                    
                    if Validate.blank(ret):
                        continue

                    unique_attr = cfg.get('unique')
                    
                    if Validate.filled(unique_attr):
                        ret_new = Data.unique_by(ret_new, Convert.to_iterable(unique_attr))
                    
                    combine_attrs = cfg.get('combine_by')
                    if Validate.filled(combine_attrs):
                        ph = Factory.placeholder(mod='hashed')
                        combine_attrs = Convert.to_iterable(combine_attrs)
                        ret_iter = ret_new
                        ret_combine = {}
                        for ret_item in ret_iter:
                            combine_key = []
                            
                            for combine_attr in combine_attrs:
                                combine_key.append(Convert.to_text(Data.get(ret_item, combine_attr, ph)))
                            
                            Data.append(ret_combine, Convert.to_md5('|'.join(combine_key)), ret_item)
                        
                        combine_args = cfg.get('combine', {})
                        combine_args['reverse'] = True

                        ret_new = []
                        for combine_values in ret_combine.values():
                            ret_new.append(Data.combine(*combine_values, **combine_args)) #type: ignore

                elif type_ == 'bool':
                    ret_new = Data.first_filled(*ret, default=None)                    
                    if ret_new == None:
                        continue
                elif type_ == 'list':
                    is_unique = cfg.get('unique')
                    if Validate.is_truthy(is_unique):
                        ret_new = list(set(ret))
                    else:
                        ret_new = ret

                self.ret.set(f'vars.{var_name}', ret_new)

    def _get_validation_schema_operation(self, args: T.Mapping[str, T.Any], vars: T.Mapping[str, T.Any]) -> dict:
        op = args.get('op', '')
        
        if op == 'facts_common':
            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'data_path': {'required': True, 'type': 'string', 'file_exists': True},
                    'mac_addr_prefix': {'required': True, 'type': 'string'},
                }},
            }
        elif op in ['facts_host']:
            ret = {}
        else:
            raise ValueError(f'Unknown operation: {op}')
        
        return ret