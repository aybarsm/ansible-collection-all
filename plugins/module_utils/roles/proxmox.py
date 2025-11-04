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
        play = Helper.play_meta(self.vars(), make_cache=True)
        self._set('ret', {'play': Helper.copy(play)})

        self._cache = Cache.load(play['cache_file'])
        self._meta_set('conf.cache.loaded', True)

        for host in self.play_batch():
            self._init_main_host(host)
        
        self._init_validate_main()
        self._set('ret.hosts', Helper.copy(self._cache.get('hosts', {})))

        if self._filled('ret.errors'):
            self.finalise()
            # self._init_prepare_main()
            
    def facts_host(self):
        host = self.host()

        self._facts_host_pve(host)
    
    def finalise(self):
        self._set('ret.cache', self._cache.all())
        
        if self.is_cache_loaded():
            Helper.fs_remove(self._get_cache_file_path())
        
        self._meta_set('conf.cache.loaded', False)
        
    def _resolve_host_pve_meta(self):
        self._set('stubs.node', self.args('node.hostname', {}))
        # self._resolve_pve_proxy_endpoint()
        self._resolve_pve_version()
    
    def _resolve_pve_version(self):
        self._set('meta.pve.version', self.pveSh('get', 'version'))

    def _resolve_pve_proxy_endpoint(self):
        cmd = self._exec_cmd('ss -tlnp | grep pveproxy') #type: ignore
        
        if cmd['rc'] != 0:
            cmd = self._exec_cmd('netstat -tlnp | grep pveproxy') #type: ignore
        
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

        ret = self._exec_cmd(cmd) #type: ignore
        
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

        ret = self._exec_module( #type: ignore
            module_name = 'aybarsm.utils.pve_sh',
            module_args = kwargs,
        )

        if Validate.filled(extract):
            return Data.get(ret, extract)
        
        return ret
    
    def _init_main_host(self, host: str)-> None:
        role_vars = list(set(Data.where(
            list(self.host_vars(host=host, default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))

        self._cache.set(f'hosts.{host}.host', host)

        for role_var in role_vars:
            cfg_key = Str.chop_start(role_var, 'proxmox__')

            if self.host_vars_has(host, role_var):
                cfg_val=self.host_vars(host, role_var)
            else:
                cfg_val=self.vars(role_var)
            
            self._cache.set(f'hosts.{host}.cfg.{cfg_key}', self._template(cfg_val))
        
        node_roles = self._cache.get(f'hosts.{host}.cfg.node_roles', [])
        is_pve = 'pve' in node_roles
        is_pve_cluster = is_pve and Validate.filled(self._cache.get(f'hosts.{host}.cfg.pve_cluster_inventory'))
        self._cache.set(f'hosts.{host}.node.is.pve', is_pve)
        self._cache.set(f'hosts.{host}.node.is.pve_cluster', is_pve_cluster)
        self._cache.set(f'hosts.{host}.node.is.pmg', 'pmg' in node_roles)
        self._cache.set(f'hosts.{host}.node.is.pbs', 'pbs' in node_roles)
        self._cache.set(f'hosts.{host}.node.is.ceph', 'ceph' in node_roles)

    def _init_validate_main(self)-> None:
        for host in self.play_batch():
            cfg = Fluent(self._cache.get(f"hosts.{host}.cfg", {}))
            is_pve_cluster = self._cache.get(f'hosts.{host}.node.is.pve_cluster')

            node_domain = str(cfg.get_filled('node_domain', '', type='str')).strip().strip('.').strip()
            node_hostname = str(cfg.get_filled('node_hostname', '', type='str')).strip().strip('.').strip()
            node_fqdn = node_hostname + ('.' + node_domain if Validate.filled(node_domain) else '')
            self._cache.set(f"hosts.{host}.node.hostname", node_hostname)
            self._cache.set(f"hosts.{host}.node.domain", node_domain)
            self._cache.set(f"hosts.{host}.node.fqdn", node_fqdn)

            if Validate.blank(node_hostname):
                self._append(
                    'ret.errors', 
                    f'[{host}]: Missing pve node name'
                )

            if is_pve_cluster:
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

                self._cache.set(f"hosts.{host}.node.pve.cluster.hosts", Helper.copy(cluster_inventory))

                cluster_missing = Data.difference(cluster_inventory, self.play_batch())
                if len(cluster_missing) > 0:
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Pve cluster members [{', '. join(cluster_missing)}] are missing in the play'
                    )
                
                invalid_cluster_name_hosts = []
                for member in Data.difference(cluster_inventory, (cluster_missing + [host])):
                    member_cluster_name = self._cache.get(f'hosts.{member}.cfg.pve_cluster_name')
                    if member_cluster_name != cluster_name:
                        invalid_cluster_name_hosts.append(member)
                
                if Validate.filled(invalid_cluster_name_hosts):
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_name_hosts)}] have invalid cluster name defined'
                    )
                
                cluster_links = list(set(cfg.get('pve_cluster_links', [])))
                if Validate.blank(cluster_links):
                    self._append(
                        'ret.errors', 
                        f'[{host}]: Pve cluster links not defined'
                    )
                else:
                    invalid_cluster_links = Data.where(
                        cluster_links,
                        lambda entry: not Validate.is_ip(entry),
                        default=[]
                    )

                    if Validate.filled(invalid_cluster_links):
                        self._append(
                            'ret.errors', 
                            f'[{host}]: Pve cluster links [{','.join(invalid_cluster_links)}] are invalid IP(s)'
                        )
                
                self._cache.set(f"hosts.{host}.node.pve.cluster.links", Helper.copy(cluster_links))
    
    def _init_prepare_main(self)-> None:
        play_hash = self._cache.get('play.id.hash')
        for host in self.play_batch():
            is_pve_cluster = is_pve_cluster = self._cache.get(f'hosts.{host}.node.is.pve_cluster')

            if is_pve_cluster:
                self._cache.append('actions', {
                    '_meta': {
                        'hash': play_hash,
                        'module': 'ansible.builtin.user',
                        'host': host,
                    },
                    'generate_ssh_key': True,
                    'name': 'root',
                    'force': False,
                    'ssh_key_file': '.ssh/id_ed25519',
                    'ssh_key_type': 'ed25519',
                    'state': 'present',
                    'ssh_key_comment': f'root@{self._cache.get(f"hosts.{host}.node.fqdn")}',
                })

        self._set('ret.actions', self._cache.get('actions', []))
    
    def _facts_host_pve(self, host: str)-> None:
        is_pve = self._cache.get(f'hosts.{host}.node.is.pve')
        if not is_pve:
            return

        # cluster = self._pve_sh(method='get', endpoint='cluster/status', extract='data')
        # local = Data.first(
        #     cluster,
        #     lambda entry: Validate.is_truthy(Data.get(entry, 'local')),
        #     default={},
        # )

        # version = self._pve_sh(method='get', endpoint='version', extract='data')
        # nodes = self._pve_sh(method='get', endpoint='nodes', extract='data')

        # node = Data.get(local, 'name')
        
        # repos = []
        # if Validate.filled(node):
        #     repos = self._pve_sh(method='get', endpoint=f'nodes/{node}/apt/repositories', extract='data')
        
        # self._cache.set(f'hosts.{host}.pve.node', node)
        # self._cache.set(f'hosts.{host}.pve.cluster', cluster)
        # self._cache.set(f'hosts.{host}.pve.version', version)
        # self._cache.set(f'hosts.{host}.pve.nodes', nodes)
        # self._cache.set(f'hosts.{host}.pve.repos', repos)

        is_pve_cluster = self._cache.get(f'hosts.{host}.node.is.pve_cluster')
        if not is_pve_cluster:
            return
        
        play_hash = self._play_hash()
        
        cluster_hosts = self._cache.get(f"hosts.{host}.node.pve.cluster.hosts", [])
        cluster_links = self._cache.get(f"hosts.{host}.node.pve.cluster.links", [])
        
        host_key = self._exec_module(
            module_name = 'ansible.builtin.slurp',
            module_args = {
                'src': '/etc/ssh/ssh_host_ed25519_key.pub'
            },
        )

        host_key = Helper.b64_decode(Data.get(host_key, 'content')).strip()
        host_key = re.sub(r'\\s+', ' ', host_key)
        host_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', host_key)
        
        if host_key:
            host_key = host_key.group(1)
        
        self._cache.set(f"hosts.{host}.node.host.key", host_key)
        
        for member in cluster_hosts:
            auth_user_result = Data.first(
                self.host_vars(member, 'auth__exec_user.results'),
                lambda entry: Data.get(entry, 'item._meta.host') == member and Data.get(entry, 'item._meta.module') == 'ansible.builtin.user' and Data.get(entry, 'item._meta.hash') == play_hash,
                default={}
            )

            if Validate.filled(auth_user_result):
                self._append('ret.actions', {
                    '_meta': {
                        'hash': play_hash,
                        'module': 'ansible.posix.authorized_key',
                        'host': host,
                    },
                    'key': Data.get(auth_user_result, 'ssh_public_key'),
                    'user': 'root',
                    'follow': True,
                    'state': 'present',
                })
            
            if Validate.filled(host_key):
                self._append('ret.actions', {
                    '_meta': {
                        'hash': play_hash,
                        'module': 'ansible.posix.authorized_key',
                        'host': host,
                    },
                    'key': Data.get(auth_user_result, 'ssh_public_key'),
                    'user': 'root',
                    'follow': True,
                    'state': 'present',
                })

    def _prepare_host(self, host: str)-> None:
        return

    def _play_hash(self):
        return self._cache.get('play.id.hash')
    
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