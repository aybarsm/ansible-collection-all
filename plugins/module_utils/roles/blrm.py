### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, re, dt, netaddr, 
    to_text, dump_, raise_if,
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
from ansible_collections.aybarsm.utils.plugins.module_utils.support.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.support.net import IP

### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Blrm(Manager):
    def facts_common(self) -> None:
        self.ret.reset({
            'hosts': {}, 
            'ip': [], 
            'services': [],
            'subnets': {},
            'play': App.Factory.Play.meta(self.vars.all()),
            'data': App.Utils.Fs.Load.json(self.args.get('config.data_path')),
        })

        for host in self.inventory():
            self._resolve_host_basics(host)
            self._resolve_host_ethers(host)
            self._resolve_host_ip_map(host)
        
        self._resolve_services()
        self._resolve_subnets()

    def facts_host(self) -> None:
        self._resolve_host_vars()
    
    def _resolve_host_basics(self, host: str)-> None:
        self.ret.set(f'hosts.{host}.tags', self.ret.get(f'data.{host}.tags', []))

    def _resolve_host_ethers(self, host: str)-> None:
        ethers = []
        
        ifaces = self.host_ansible_facts(host, 'interfaces', [])
        if len(ifaces) == 0:
            for key_, fact in self.host_ansible_facts(host, '', {}).items():
                if key_ not in ifaces or not App.Validate.Data.mapping(fact):
                    continue

                if App.Validate.Data.blank(fact.get('device')) or fact.get('type') != 'ether':
                    continue

                ethers.append(fact)
        
        self.ret.set(f'hosts.{host}.ethers', ethers)
    
    def _resolve_host_ip_map(self, host: str)-> None:
        ret = []
        ethers = self.ret.get(f'hosts.{host}.ethers', [])
        hn_sb = re.sub(r'^(.*?)(0)([1-9])-(.*?)(0)([1-9])$', '\\1\\3-\\4\\6', host)

        for ip_map in self.ret.get(f'data.{host}.ip.map', []):            
            entry = Fluent(ip_map)

            if entry.blank('bind'):
                continue
            
            entry['ids'] = App.Str.start(str(entry.get('ids')).strip().strip('-').strip(), '-') if entry.filled('ids') else ''
            entry['hostname'] = entry.filled_or('id', (host + entry['ids']))
            entry['fqdn'] = entry.filled_or('fqdn', App.Str.finish(entry['hostname'], f'.{self.domain(host)}'))

            if host != hn_sb:
               hostname_alt = hn_sb + entry['ids']
               entry.set('_alt.hostname', hostname_alt)
               entry.set('_alt.fqdn', App.Str.finish(hostname_alt, f'.{self.domain(host)}'))

            ether = {}
            if entry.filled('mac'):
                ether = App.Data.find(
                    ethers,
                    lambda dev: dev.get('perm_macaddress', '') == entry['mac'] or dev.get('macaddress', '') == entry['mac'], 
                    {}
                )
                
            entry['device'] = ether.get('device', None)
            entry.unset('ids')

            if entry.filled('cfg'):
                entry['cfg'] = list(set(entry['cfg']))

            self.ret.set(f'hosts.{host}.iface.{entry['bind']}', entry.all())
            
            addresses = App.Data.map(entry.get('addr', []), lambda item: IP.make(item))
            gateways = App.Data.map(entry.get('gw', []), lambda item: IP.make(item))
            
            for ip in addresses:
                isPrimary = entry.truthy('primary', False)
                if isPrimary and self.ret.blank(f'hosts.{host}.ip.id_{ip.short.proto}'):
                    self.ret.set(f'hosts.{host}.ip.id_{ip.short.proto}', ip.short.addr)
                
                gw = App.Data.find(gateways, lambda item: item.version == ip.version, default={})
                self.meta.append('ip', {'host': host, 'ip': ip, 'gw': gw})
                
                ret.append(
                    entry.copy().
                    combine(
                        ip.to_dict(), 
                        {'host': host, 'primary': isPrimary}, 
                        {'gw': App.Convert.To.Ansible.storage(gw)},
                    recursive=True)
                    .all()
                )

        if App.Validate.Data.filled(ret):
            self.ret.append('ip', *ret)
            self.ret.set(f'hosts.{host}.ip.all', ret)
    
    def _resolve_services(self)-> None:
        for id, cfg in dict(self.ret.get('data.common.services', {})).items():
            id = str(id)
            entry = Fluent(cfg)
            entry['id'] = id
            entry.unset('v4', 'v6')
            
            raise_if(
                entry.blank('host') and entry.blank('addr'),
                f'Invalid service [{id}] configuration with missing host and addresss',
            )

            entry['addr'] = App.Data.map(entry.get('addr', []), lambda item: IP.make(item))
            entry['v4'] = App.Data.find(entry['addr'], lambda item: item.version == 4, {})
            entry['v6'] = App.Data.find(entry['addr'], lambda item: item.version == 6, {})

            if entry.blank('host'):
                cidrs = App.Data.map(entry['addr'], lambda item: item.short.cidr)                
                entry['host'] = App.Data.get(App.Data.find(
                    self.meta.get('ip', []), 
                    lambda item: item['ip'].contains(*cidrs),
                    default={}
                ), 'host')

            raise_if(
                entry.blank('host'),
                f'Invalid service [{id}] configuration: could not resolve host'
            )

            if entry.blank('type'):
                service_type_regex = self.meta.filled_or(
                    'service_type_regex', 
                    lambda: self._make_service_type_regex()
                )
                entry['type'] = re.sub(r'^([a-zA-Z]+)[\d]+$', '\\1', re.sub(rf'{service_type_regex}', '', id))
            
            entry['mac'] = entry.filled_or(
                'mac', 
                lambda: App.Factory.Net.random_mac(self.args.get('config.mac_addr_prefix'), id)
            )
            entry['fqdn'] = entry.filled_or(
                'fqdn',
                lambda: id.strip('.') + '.' + self.domain().strip('.')
            )
            entry['zone'] = App.Str.finish(App.Str.after(entry['fqdn'], id).strip('.'), '.')
            entry['record'] = App.Str.finish(entry['fqdn'], '.')
            
            self.ret.append('services', entry.all())
            self.ret.set(f'hosts.{entry['host']}.services.{entry['type']}', entry.all())
    
    def _resolve_subnets(self)-> None:
        subnets = App.Data.map(
            self.ret.get('data.common.ip.subnets', []),
            lambda item: IP.make(item)
        )

        subnets.extend(App.Data.filter(
            App.Data.pluck(self.meta.get('ip', []), 'ip'),
            lambda item: item.ip.is_global()
            )
        )

        private = App.Data.map(
            App.Data.filter(subnets, lambda item: not item.ip.is_global()),
            lambda item: item.to_dict()
        )
        public = App.Data.map(
            App.Data.filter(subnets, lambda item: item.ip.is_global()),
            lambda item: item.single
        )
        public = App.Data.map(netaddr.cidr_merge(public), lambda item: IP.make(item).to_dict())

        self.ret.set('subnets', private + public)

    def _resolve_host_vars(self)-> None:
        host = self.host()
        vars = self.host_var_default(host, 'blrm__vars', [])
        glue = self.host_var_default(host, 'blrm__var_glue', '_')
        suffixes = self.host_var_default(host, 'blrm__var_suffixes', ['cli', 'host', 'group', 'all', 'data'])
        defaults = self.host_var_default(host, 'blrm__var_defaults', {})

        if len(suffixes) == 0 or len(vars) == 0:
            return
        
        for cfg in vars:
            type_ = cfg.get('type', '')
            names_ = App.Convert.To.enumeratable(cfg.get('name', ''))

            if type_ not in ['list', 'dict', 'list_of_dicts', 'bool']:
                raise ValueError(f'Invalid var config type [{type_}] for [{to_text(names_)}]')

            for var_name in names_:
                if str(var_name).strip() == '':
                    raise ValueError(f'Blank var name')
                
                results = {}
                
                for suffix in suffixes:
                    var_name_suffix = f'{var_name}{glue}{suffix}'
                    val = self.host_var_default(host, var_name_suffix, App.Sentinel.UNSET)

                    if val == App.Sentinel.UNSET:
                        continue

                    val = self._resolve_host_var_suffix_value(val, suffix, type_)

                    if App.Validate.Data.blank(val):
                        continue
                    
                    results[suffix] = val
                
                if App.Validate.Data.blank(results):
                    if var_name in defaults:
                        self.ret.set(f'vars.{var_name}', defaults[var_name])
                    continue
                
                var_value = None

                if type_ == 'dict':
                    var_value = self._resolve_dict_host_var(cfg, results)
                elif type_ == 'bool':
                    var_value = self._resolve_bool_host_var(results)
                elif type_ == 'list':
                    var_value = self._resolve_list_host_var(cfg, results)
                elif type_ == 'list_of_dicts':
                    var_value = self._resolve_list_of_dicts_host_var(cfg, results)

                if var_value != None:
                    self.ret.set(f'vars.{var_name}', var_value)
    
    def _resolve_host_var_suffix_value(self, value: t.Any, suffix: str, type_: str) -> t.Any:
        value = self._template(value)

        if suffix == 'cli':
            value = to_text(value, strip_quotes=True)
            value = App.Convert.To.json_safe(value) if type_ != 'bool' else value
        
        if type_ == 'bool':
            return True if App.Validate.Data.truthy(value) else (False if App.Validate.Data.falsy(value) else None)
        
        if type_ in ['list', 'list_of_dicts']:
            return App.Convert.To.enumeratable(value)
        
        return value
    
    def _resolve_dict_host_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> dict[t.Any, t.Any]:
        combine_kwargs = cfg.get('combine', {})
        combine_kwargs['reverse'] = True

        return  App.Data.combine(*results.values(), **combine_kwargs)
    
    def _resolve_bool_host_var(
        self, 
        results: dict[str, t.Any], 
    ) -> t.Optional[bool]:
        return App.Data.find(results.values(), lambda item: item in [True, False])
    
    def _resolve_list_host_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> t.Optional[list[t.Any]]:
        ret = App.Data.flatten(results.values(), 1)

        if App.Validate.Data.truthy(cfg.get('unique', None)):
            ret = App.Data.uniq(ret)
        
        return ret
    
    def _resolve_list_of_dicts_host_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> t.Optional[list[t.Mapping[t.Any, t.Any]]]:
        ret = App.Data.flatten(results.values(), 1)
        filterable = App.Validate.Data.truthy(cfg.get('filter', None))
        unique_by: list[str] = App.Convert.To.enumeratable(cfg.get('unique_by', []))
        combine_by: list[str] = App.Convert.To.enumeratable(cfg.get('combine_by', []))
        combine_kwargs = dict(cfg.get('combine', {}))
        combine_kwargs['reverse'] = True
        no_dot = cfg.pop('no_dot', None) == True

        ret = App.Data.reject(
            ret, 
            lambda item: not isinstance(item, t.Mapping) or (filterable and (App.Validate.Data.truthy(item.get('_skip', None)) or App.Validate.Data.falsy(item.get('_keep', None))))
        )

        if App.Validate.Data.blank(ret):
            return None

        if len(unique_by) > 0:
            ret = App.Data.uniq_by(ret, unique_by)
            # ret = App.Data.uniq(ret, unique_by)
            # ret = App.Pydash.uniq_by(ret, lambda item: '|'.join([to_text(App.Data.get(item, uniq_attr, App.Sentinel.UNSET, no_dot)) for uniq_attr in unique_by]))

        if len(combine_by) > 0:
            ret = App.Data.combine_by(ret, combine_by, no_dot, **combine_kwargs)
        
        return ret

    def _make_service_type_regex(self) -> str:
        groups = App.Data.reject(
            self.inventory_groups(), 
            lambda item: item in ['all', 'ungrouped'] or str(item).startswith('_')
        )

        groups = App.Data.map(groups, lambda item: re.escape(item))
        return '^([' + '|'.join(groups) + ']+\\-)'

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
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