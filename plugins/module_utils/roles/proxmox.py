import re, json
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from pydash import is_json
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Proxmox(RoleManager):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)

    def get_result(self, module: Optional[ActionBase] = None):
        self._module = module

        op_name = self.op('')
        if Validate.has_method(self, op_name):
            getattr(self, op_name)()

        if self.is_cache_loaded():
            self._cache.save()

        return self._('ret', {})
    
    def init(self):
        play_meta = Helper.play_meta(self.vars(), make_cache=True)
        self._set('ret', {'play': Helper.copy(play_meta)})

        cache = Cache.load(play_meta['cache_file'])

        for host in self.play_batch():
            role_vars = list(set(Data.where(
                list(self.host_vars(host=host, default={}).keys()),
                lambda var_name: str(var_name).startswith('proxmox__'),
                default=[]
            )))

            cache.set(f'hosts.{host}.host', host)

            for role_var in role_vars:
                cfg_key = Str.chop_start(role_var, 'proxmox__')

                if self.host_vars_has(host, role_var):
                    cfg_val=self.host_vars(host, role_var)
                else:
                    cfg_val=self.vars(role_var)
                
                cache.set(f'hosts.{host}.cfg.{cfg_key}', self._template(cfg_val))
        
        cache = self._validate_init(cache)

        cache.save()
    
    def finalise(self):
        self._set('ret', {'cache': self._cache.all()})
        
        if self.is_cache_loaded():
            Helper.fs_remove(self._get_cache_file_path())
        
        self._meta_set('conf.cache.loaded', False)
    
    def facts_host(self):
        host = self.host()

        is_enterprise = self._cache.get(f'hosts.{host}.cfg.enterprise', False)
        node_roles = self._cache.get(f'hosts.{host}.cfg.node_roles', [])
        
        if 'pve' in node_roles:
            cluster = self._pve_sh(method='get', endpoint='cluster/status', extract='data')
            local = Data.first(
                cluster,
                lambda entry: Validate.is_truthy(Data.get(entry, 'local')),
                default={},
            )

            version = self._pve_sh(method='get', endpoint='version', extract='data')
            nodes = self._pve_sh(method='get', endpoint='nodes', extract='data')

            node = Data.get(local, 'name')
            
            repos = []
            if Validate.filled(node):
                repos = self._pve_sh(method='get', endpoint=f'nodes/{node}/apt/repositories', extract='data')
            
            self._cache.set(f'hosts.{host}.pve.node', node)
            self._cache.set(f'hosts.{host}.pve.cluster', cluster)
            self._cache.set(f'hosts.{host}.pve.version', version)
            self._cache.set(f'hosts.{host}.pve.nodes', nodes)
            self._cache.set(f'hosts.{host}.pve.repos', repos)
        
    def _resolve_host_pve_meta(self):
        self._set('stubs.node', self.args('node.hostname', {}))
        # self._resolve_pve_proxy_endpoint()
        self._resolve_pve_version()
    
    def _resolve_pve_version(self):
        self._set('meta.pve.version', self.pveSh('get', 'version'))

    def _resolve_pve_proxy_endpoint(self):
        cmd = self._module._low_level_execute_command('ss -tlnp | grep pveproxy') #type: ignore
        
        if cmd['rc'] != 0:
            cmd = self._module._low_level_execute_command('netstat -tlnp | grep pveproxy') #type: ignore
        
        if cmd['rc'] != 0:
            raise RuntimeError('Could not resolve pve proxy endpoint: Commands have failed.')
        
        ret = re.sub(r'\s+', ' ', str(cmd['stdout']).strip())
        if Validate.blank(ret):
            raise RuntimeError('Could not resolve pve proxy endpoint: Blank stdout.')
        
        segments = ret.split(' ')
        if len(segments) < 4:
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid stdout segments.')
        
        ret = str(segments[3]).strip()
        if Validate.blank(ret):
            raise RuntimeError('Could not resolve pve proxy endpoint: Blank segment.')
        
        if Validate.str_startswith(ret, '*', ':'):
            ret = '127.0.0.1:' + ret.strip('*').strip(':').strip()
        
        self._set('meta.pve.proxy.raw', ret)
        
        ip = Str.before_last(ret, ':')
        if not Validate.is_ip(ip):
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid IP.')
        
        self._set('meta.pve.proxy.ip', str(ip))
        
        port = Str.after_last(ret, ':')
        if not Validate.str_is_numeric(port) or int(port) < 1 or int(port) > 65535:
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid Port.')
        
        self._set('meta.pve.proxy.port', int(port))
        self._set('meta.pve.proxy.ep', str(ip) + ':' + str(port))
    
    def pveSh(self, method: str, endpoint: str, data: Mapping = {}):
        method = method.lower()
        query = self._get_validated_pvesh_query(method, endpoint, self._('stubs', {}))
        data = dict(data)

        cmd = [
            'pvesh',
            query['method'],
            query['endpoint'],
            '--output-format=json'
        ]

        cmd = ' '.join(cmd)

        ret = self._module._low_level_execute_command(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        ret = str(ret['stdout']).strip()
        if not Validate.is_json_string(ret):
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: Invalid json string: {ret}')
        
        return json.loads(ret)
    
    @staticmethod
    def _get_validated_pvesh_query(method: str, endpoint: str, replacements: Mapping)-> dict:
        method = method.strip()
        endpoint = re.sub('}+', '}', re.sub(r'{+', '{', endpoint))
        replacements = dict(replacements)
        
        schema = {
            'method': {
                'required': True,
                'empty': False,
                'type': 'string', 
                'allowed': ['create', 'delete', 'get', 'ls', 'set', 'usage']
            },
            'endpoint': {'required': True, 'empty': False, 'type': 'string'},
            'replacements': {'required': False, 'type': 'dict', 'allow_unknown': True},
        }

        required = list(set(re.findall(r'{([a-zA-Z0-9_-]+)}', endpoint)))
        for req in required:
            if schema['replacements']['required'] == False:
                schema['replacements']['required'] = True
            
            Data.set(schema, f'replacements.schema.{req}', {'required': True, 'empty': False, 'type': 'string'})
        
        ret = {
            'method': method,
            'endpoint': endpoint,
            'replacements': replacements,
        }

        v = Validator(schema) # type: ignore
        if v.validate(ret) != True: # type: ignore
            raise ValueError(v.error_message()) # type: ignore
        
        ret = v.normalized(ret) # type: ignore
        ret['endpoint'] = '/' + Helper.replace_stubs(ret['endpoint'], replacements)

        return ret

    def _pve_sh(self, **kwargs):
        extract = kwargs.pop('extract')

        ret = self._module._execute_module( #type: ignore
            module_name = 'aybarsm.utils.pve_sh',
            module_args = kwargs,
            task_vars = self.vars()
        )

        if Validate.filled(extract):
            return Data.get(ret, extract)
        
        return ret
    
    def _validate_init(self, cache: Fluent)-> Fluent:
        for host in self.play_batch():
            cfg = Fluent(cache.get(f"hosts.{host}.cfg", {}))
            is_pve = cfg.contains('node_roles', 'pve')

            node_domain = str(cfg.get_filled('node_domain', '', type='str')).strip().strip('.').strip()
            node_hostname = str(cfg.get_filled('node_hostname', '', type='str')).strip().strip('.').strip()
            node_fqdn = node_hostname + ('.' + node_domain if Validate.filled(node_domain) else '')
            cache.set(f"hosts.{host}.node.hostname", node_hostname)
            cache.set(f"hosts.{host}.node.domain", node_domain)
            cache.set(f"hosts.{host}.node.fqdn", node_fqdn)

            if Validate.blank(node_hostname):
                self._append(
                    'ret.errors', 
                    f'[{host}]: Missing pve node name'
                )

            if is_pve and cfg.filled('pve_cluster_inventory'):
                cluster_name = cfg.get('pve_cluster_name')
                if Validate.blank(cluster_name):
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Missing pve cluster name'
                    )

                cluster_initatitor = cfg.get('pve_cluster_initatitor')
                if Validate.blank(cluster_initatitor) or cluster_initatitor not in self.inventory():
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Invalid pve cluster initatitor host'
                    )

                cluster_inventory = self._lookup(
                    'ansible.builtin.inventory_hostnames', 
                    cfg.get('pve_cluster_inventory')
                )

                cluster_missing = Data.difference(cluster_inventory, self.play_batch())
                if len(cluster_missing) > 0:
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Pve cluster members [{', '. join(cluster_missing)}] are missing in the play'
                    )
                
                invalid_cluster_name_hosts = []
                for member in Data.difference(cluster_inventory, (cluster_missing + [host])):
                    member_cluster_name = cache.get(f'hosts.{member}.cfg.pve_cluster_name')
                    if member_cluster_name != cluster_name:
                        invalid_cluster_name_hosts.append(member)
                
                if Validate.filled(invalid_cluster_name_hosts):
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_name_hosts)}] have invalid cluster name defined'
                    )

        
        return cache
    
    @staticmethod
    def _get_pve_cluster_validation_schema():
        return {

        }

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in 'init':
            ret = {}
        elif op in ['facts_host', 'finalise']:
            ret = {
                'play': {'type': 'dict', 'required': True, 'empty': False, 'allow_unknown': True},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret