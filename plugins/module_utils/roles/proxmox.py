import typing as T
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.constants import CONF as ROLE_CONF
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Validate, Utils

class Proxmox(RoleManager):
    _CONF = ROLE_CONF

    def host_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_init import HostDataInit
        HostDataInit(self).run()

    def role_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_init import RoleDataInit
        RoleDataInit(self).run()

    def role_data_consolidate(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_consolidate import RoleDataConsolidate
        # RoleDataConsolidate(self).run()
    
    def query_host_actions(self):
        search = Data.all_except(self.args('config', {}), meta=True)
        search['recv_host'] = self.host()
        self._set('ret', {'search': search})
    
    def _resolve_role_var_type(self, cfg_key: str, cfg_val: T.Any)-> T.Any:
        cfg_val_type = self._conf(f'role_cfg_types.{cfg_key}')
        if Validate.blank(cfg_val_type):
            return cfg_val
        
        if cfg_val_type == 'truthy':
            return Validate.truthy(cfg_val)
        elif cfg_val_type == 'falsy':
            return Validate.falsy(cfg_val)
        elif cfg_val_type == 'iterable':
            return Convert.to_iterable(cfg_val)
        elif cfg_val_type in ['int', 'integer']:
            return int(cfg_val)
        elif cfg_val_type in ['str', 'string', 'text']:
            return Convert.to_text(cfg_val)
        else:
            raise ValueError(f'Undefined role var type [{cfg_val_type}]')
    
    def _resolve_role_vars(self) -> None:
        role_vars = list(set(Data.where(
            list(self.vars(default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))
        
        for role_var in role_vars:
            cfg_key = Str.chop_start(role_var, 'proxmox__')
            
            self.cache.set(f'role.cfg.{cfg_key}', self._template(self.vars(role_var)))

    def _pve_sh(self, method: str, endpoint: str, options: str = ''):
        method = method.strip().lower()
        if method not in ['create', 'delete', 'get', 'ls', 'set', 'usage']:
            raise ValueError(f'Invalid pvesh method [{method}]')
        
        endpoint = '/' + str(endpoint).strip().strip('/')

        cmd = f'pvesh {method} {endpoint} --output-format=json'
        if Validate.filled(options):
           cmd += f' {options.strip()}'

        ret = self._exec_cmd(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        ret = str(ret['stdout']).strip()
        if not Validate.str_is_json(ret):
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: Invalid json string: {ret}')
        
        return Utils.json_parse(ret)
    
    def _pve_cm(self, method: str, options: str = '', **kwargs)-> dict:
        import re
        method = method.strip().lower()
        if method not in ['qdevice', 'addnode', 'apiver', 'create', 'delnode', 'add', 'expected', 'keygen', 'mtunnel', 'nodes', 'status', 'updatecerts']:
            raise ValueError(f'Invalid pvecm method [{method}]')

        no_exception = Validate.truthy(kwargs.pop('no_exception', False))
        lines = Validate.truthy(kwargs.pop('lines', False))
        clean_lines = Validate.truthy(kwargs.pop('clean_lines', False))

        cmd = f'pvecm {method}'
        if Validate.filled(options):
           cmd += f' {options.strip()}'

        ret = self._exec_cmd(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0 and not no_exception:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        if lines or clean_lines:
            if clean_lines:
                ret['lines'] = Data.reject(Data.map(
                    ret.get('stderr_lines', []) + ret.get('stdout_lines', []),
                    lambda entry: re.sub(r'\s+', ' ', str(entry).strip())
                ),
                lambda entry: Validate.blank(entry)) 
        
        return ret

    def _play_hash(self):
        return self.cache.get('play.id.hash')
    
    def _is(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.is.{of}'))
    
    def _is_pve(self, host: str)-> bool:
        return self._is(host, 'pve')

    def _is_ceph(self, host: str)-> bool:
        return self._is(host, 'ceph')

    def _is_pve_cluster(self, host: str)-> bool:
        return self._is(host, 'pve_cluster')
    
    def _is_pbs(self, host: str)-> bool:
        return self._is(host, 'pbs')
    
    def _is_pmg(self, host: str)-> bool:
        return self._is(host, 'pmg')
    
    def _has(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.has.{of}'))
    
    def _run_tag(self, *args):
        for tag_ in args:
            tag_key = self._get_play_run_tag_key(tag_)
            if Validate.truthy(self.cache.get(f'play.tags.{tag_key}')):
                return True

        return False
    
    def _conf(self, key: str = '', default = None):
        return Data.get(ROLE_CONF, Convert.to_data_key(key), default)
    
    def _get_host(self, host: str, key: str = '', default = None):
        return self.cache.get(Convert.to_data_key(f'hosts.{host}', key), default)
    
    def _get_host_cfg(self, host: str, key: str = '', default = None):
        return self.cache.get(Convert.to_data_key(f'hosts.{host}.cfg', key), default)

    def _get_node(self, host: str, key: str = '', default = None):
        return self.cache.get(Convert.to_data_key(f'hosts.{host}.node', key), default)

    def _get_host_pve(self, host: str, key: str = '', default = None):
        return self.cache.get(Convert.to_data_key(f'hosts.{host}.pve', key), default)
    
    def _get_host_pve_cluster(self, host: str, key: str = '', default = None):
        return self.cache.get(Convert.to_data_key(f'hosts.{host}.pve.cluster', key), default)
    
    def _get_pve(self, key: str = '', default: T.Any = None):
        return self.cache.get(Convert.to_data_key('pve', key), default)
    
    def _get_pve_clusters(self)-> list:
        return list(self.cache.get(Convert.to_data_key('pve.clusters'), {}).keys())
    
    def _get_pve_cluster(self, name: str, key: str = '', default: T.Any = None):
        return self.cache.get(Convert.to_data_key(f'pve.clusters.{name}', key), default)

    
    def _get_pve_sh_endpoint(self, host: str, endpoint: str)-> str:
        for stub in ['node']:
            stub_val = self._get_pve(host, f'info._meta.{stub}')
            if Validate.filled(stub_val):
                endpoint = endpoint.replace(f'{{{stub}}}', Convert.to_text(stub_val))
        
        return endpoint
    
    def to_module_action(self, module: str, host: str, **kwargs)-> dict:
        ret = {
            '_meta': {
                'hash': self._play_hash(),
                'module': module,
                'host': host,
            },
            '_module': {
                'become': True,
            },
        }

        _meta = kwargs.pop('_meta', {})
        if Validate.filled(_meta):
            ret['_meta'] = Data.combine(_meta, ret['_meta'], recursive = True)
        
        _module = kwargs.pop('_module', {})
        if Validate.filled(_module):
            ret['_module'] = Data.combine(_module, ret['_module'], recursive = True)
        
        kwargs = dict(kwargs)
        if module in ['aybarsm.utils.pve_sh', 'aybarsm.utils.pve_cm']:
            include_parsed_cmd = Validate.truthy(kwargs.pop('include_parsed_cmd', False))
            cmd_parts = ['pvesh' if module == 'aybarsm.utils.pve_sh' else 'pvecm']

            kwargs['method'] = str(kwargs['method']).lower()
            cmd_parts.append(kwargs['method'])
            
            if module == 'aybarsm.utils.pve_sh':
                kwargs['endpoint'] = self._get_pve_sh_endpoint(host, kwargs['endpoint'])
                cmd_parts.append(kwargs['endpoint'])
            
            new_args = []
            params = kwargs.pop('params', [])
            for param_ in params:
                new_args.append(str(param_).strip().strip('-').strip())
                
            if Validate.filled(kwargs.get('args'), type='str'):
                new_args.append(Str.start(str(kwargs['args']), '--'))
            elif Validate.filled(kwargs.get('args'), type='iterable'):
                for arg in kwargs.get('args', []):
                    new_args.append(Str.start(str(arg).strip(), '--'))
            # elif Validate.filled(kwargs.get('args'), type='mapping'):
            #     new_args.append(ProxmoxHelper.pvesh_flatten_args(kwargs.get('args', {})))
                
            kwargs['args'] = ' '.join(new_args)
            cmd_parts.append(kwargs['args'])
        
            if include_parsed_cmd:
                Data.set_(ret, '_meta.parsed_cmd', ' '.join(cmd_parts))

        return Data.combine(ret, kwargs, recursive=True)
    
    def _is_play_deployment(self)-> bool:
        tags_deploy = Data.where(
            self._CONF['tags'],
            lambda entry: str(entry) == 'deploy' or str(entry).endswith('::deploy'),
            default = []
        )

        return Validate.filled(tags_deploy) and self._run_tag(*tags_deploy)
    
    @staticmethod
    def _get_play_run_tag_key(tag_: str)-> str:
        import re
        return re.sub(r'\:+', ':', tag_).replace(':', '.')

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in ['role_data_init', 'host_data_init', 'role_data_consolidate', 'debug']:
            ret = {}
        elif op == 'query_host_actions':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])
            ret = {
                'config': {
                    'type': 'dict',
                    'required': True,
                    'empty': False,
                    'allow_unknown': True,
                    'schema': {
                        'hash': {
                            'type': 'md5',
                            'required': True,
                            'empty': False,
                        },
                        'host': {
                            'type': 'string',
                            'required': True,
                            'empty': False,
                            'allowed': inventory,
                        },
                    }
                }
            }
        else:
            raise ValueError(f'Unknown operation: {op}')
        
        return ret
    
    @staticmethod
    def _to_pve_cm_cluster_action(
        method: str,
        name: str, 
        link_primary: str, 
        links: T.Iterable[str],
        link_priorities: T.Optional[T.Mapping] = None,
        node_id: T.Optional[int] = None,
        votes: T.Optional[int] = None,
    )-> dict:
        meta_ = {'links_done': []}
        args = []
        
        if method == 'add':
            args.append('use_ssh')
        
        links = list(links)
        links.insert(0, link_primary)
        
        if not link_priorities:
            link_priorities = {}
        
        if not node_id:
            node_id = 0
        
        if not votes:
            votes = 0

        for link_ in links:
            if link_ in meta_['links_done']:
                continue
            
            link_arg = f'link{str(len(meta_['links_done']))} address={link_}'
            if link_ in link_priorities:
                link_arg += f',priority={str(link_priorities.get(link_))}'
            
            args.append(link_arg)
            Data.append(meta_, 'links_done', link_, unique=True)
        
        if node_id > 0:
            args.append(f'nodeid {str(node_id)}')
        
        if votes > 0:
            args.append(f'votes {str(votes)}')

        params = []
        if method in ['create', 'add']:
            params = [name]
        
        return {
            'include_parsed_cmd': True,
            'params': params,
            '_meta': {
                'segment': 'pve::cluster::deploy',
                'purpose': f'cluster_{method}',
            },
            'method': method,
            'args': args,
        }
    
    @staticmethod
    def serialize_arg_value(value: str|int|float|bool, escape: bool = True, wrap: bool = True)-> str:
        if Validate.is_type_name(value, 'bool'):
            return '1' if value else '0'
        elif Validate.is_type_name(value, 'int', 'float'):
            return Convert.to_native(value)
        else:
            value = Convert.to_native(value)

            if escape:
                value = Str.escape_quotes(value)
            
            if wrap:
                value = Str.wrap(value, '"', '"')
            
            return value
    
    @staticmethod
    def flatten_args(params: T.Mapping, **kwargs)-> dict:
        params = Data.dot(params, sort=True)
        packed = kwargs.pop('packed', [])
        meta = {
            'last': None,
            'done': [],
        }
        ret = {}

        for key, value in params.items():
            key = str(key)
            
            if '.' not in key:
                ret[key] = Proxmox.serialize_arg_value(value) if Validate.filled(value) else ''
                continue
                
            value = Proxmox.serialize_arg_value(value, False, False)

            segments = key.split('.')
            nested = len(segments) > 2
            master_sequence = Validate.is_str_int(segments[1])
            master_unpacked = master_sequence and segments[0] not in packed
            
            if master_unpacked:
                master_key = f'{segments[0]}{segments[1]}'
            else:
                master_key = segments[0]
            
            if meta['last'] != None and meta['last'] != master_key:
                ret[meta['last']] = Proxmox.serialize_arg_value(ret[meta['last']])
                meta['done'].append(meta['last'])
            
            if master_key not in ret:
                ret[master_key] = ''
            
            is_sequence = Validate.is_str_int(segments[-1])
            is_parent_sequence = Validate.is_str_int(segments[-2])
            glue = ',' if not is_sequence else (';' if len(segments) > 2 else ',')

            if is_sequence:
                if segments[-1] == '0':
                    if nested and not is_parent_sequence:
                        ret[master_key] += f',{segments[-2]}={value}'
                    else:
                        ret[master_key] += f'{value}'
                else:
                    ret[master_key] += f'{glue}{value}'
            else:
                ret[master_key] += f'{glue}{segments[-1]}={value}'
            
            ret[master_key] = str(ret[master_key]).strip().strip(glue).strip()

            meta['last'] = master_key
        
        if meta['last'] != None and meta['last'] not in meta['done']:
            ret[meta['last']] = Proxmox.serialize_arg_value(ret[meta['last']])
            meta['done'].append(meta['last'])
        
        return ret

    @staticmethod
    def command_flatten_args(params: T.Mapping, **kwargs)-> str:
        ret = []
        
        for key_, value_ in Proxmox.flatten_args(params, **kwargs).items():
            entry = f'{Str.start(key_, '--')}'
            
            if Validate.filled(value_):
                entry += f' {value_}'
            
            ret.append(entry)
        
        return ' '.join(ret)