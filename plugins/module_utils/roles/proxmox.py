import re, json, base64
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class Proxmox(RoleManager):
    _CONF = {
        'default_role_cfg': ['node_ssh_port', 'enterprise']
    }
    
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)

    def get_result(self, module = None):
        self._module = module

        op_name = self.op('')
        if Validate.has_method(self, op_name):
            getattr(self, op_name)()

        if self.is_cache_loaded():
            self._cache.save()

        return self._('ret', {})

    def init_role(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.initiate_role import InitiateRole
        InitiateRole(self).run()
            
    def init_host(self):
        host = self.host()

        self._init_host_pve(host)
        # self._actions_host_pve_cluster(host)
    
    def finalise(self):
        self._set('ret.cache', self._cache.all())
        
        if self.is_cache_loaded():
            Helper.fs_remove(self._get_cache_file_path())
        
        self._meta_set('conf.cache.loaded', False)

    def _init_host_pve(self, host: str)-> None:
        if not self._is(host, 'pve'):
            return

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
        
        self._set('ret.pve.node', node)
        self._set('ret.pve.cluster', cluster)
        self._set('ret.pve.version', version)
        self._set('ret.pve.nodes', nodes)
        self._set('ret.pve.repos', repos)
    
    def _actions_host_pve_cluster(self, host: str)-> None:
        if not self._is(host, 'pve_cluster'):
            return

        play_hash = self._play_hash()
        cluster_hosts = self._cache.get(f"hosts.{host}.pve.cluster.hosts", [])
        for member in cluster_hosts:
            self._resolve_host_preparations(member)
            member_fqdn = self._cache.get(f"hosts.{member}.node.fqdn", [])
            member_pub_key = self._cache.get(f'hosts.{member}.node.pub_key')
            member_host_key = self._cache.get(f'hosts.{member}.node.host_key')
            
            if Validate.filled(member_pub_key):
                self._append('ret.actions', {
                    '_meta': {
                        'hash': play_hash,
                        'module': 'ansible.posix.authorized_key',
                        'host': host,
                    },
                    '_module': {
                        'become': True,
                    },
                    'comment': f'root@{member_fqdn}',
                    'key': f'ssh-ed25519 {member_pub_key}',
                    'user': 'root',
                    'follow': True,
                    'state': 'present',
                })
            
            if Validate.filled(member_host_key):
                self._append('ret.actions', {
                    '_meta': {
                        'hash': play_hash,
                        'module': 'ansible.builtin.known_hosts',
                        'host': host,
                    },
                    '_module': {
                        'become': True,
                    },
                    'key': f'{member_fqdn} ssh-ed25519 {member_host_key}',
                    'name': member_fqdn,
                    'state': 'present',
                })

    def _pve_sh(self, **kwargs):
        extract = kwargs.pop('extract')

        ret = self._exec_module( #type: ignore
            module_name = 'aybarsm.utils.pve_sh',
            module_args = kwargs,
        )

        if Validate.filled(extract):
            return Data.get(ret, extract)
        
        return ret
    
    def _resolve_host_preparations(self, host: str)-> None:
        if self._cache.blank(f'hosts.{host}.node.pub_key'):
            pub_key = self.host_vars(host, 'proxmox__exec_cluster_user_pam_root.ssh_public_key')
            if Validate.filled(pub_key):
                pub_key = re.sub(r'\\s+', ' ', pub_key)
                pub_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', pub_key)
                if pub_key:
                    pub_key = str(pub_key.group(1)).strip()
            
            self._cache.set(f'hosts.{host}.node.pub_key', pub_key)

        if self._cache.blank(f'hosts.{host}.node.host_key'):
            host_key = self.host_vars(host, 'proxmox__get_cluster_node_host_key_file.content')
            if Validate.filled(host_key):
                host_key = Helper.b64_decode(str(host_key).strip()).strip()
                host_key = re.sub(r'\\s+', ' ', host_key)
                host_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', host_key)
                if host_key:
                    host_key = str(host_key.group(1)).strip()
            
            self._cache.set(f"hosts.{host}.node.host_key", host_key)
        
        if self._cache.blank(f'hosts.{host}.node.hosts_file'):
            hosts_file = self.host_vars(host, 'proxmox__get_cluster_node_hosts_file.content')
            if Validate.filled(hosts_file):
                hosts_file = Helper.b64_decode(str(hosts_file).strip()).strip()
                hosts_file = self._lookup(
                    'aybarsm.all.role_network',
                    op='parse_hosts_file',
                    config={'content': hosts_file}
                )
                self._cache.set(f"hosts.{host}.node.hosts_file", hosts_file)

    def _play_hash(self):
        return self._cache.get('play.id.hash')
    
    def _get_host_cfg(self, host: str)-> Fluent:
        return Fluent(self._cache.get(f"hosts.{host}.cfg", {}))
    
    def _is(self, host: str, of: str):
        return Validate.truthy(self._cache.get(f'hosts.{host}.is.{of}'))
    
    def _get_node_hostname(self, host: str):
        return self._cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_domain(self, host: str):
        return self._cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_fqdn(self, host: str):
        return self._cache.get(f'hosts.{host}.node.fqdn', '')
    
    def _get_node_ssh_port(self, host: str):
        return self._cache.get(f'hosts.{host}.node.ssh_port')
    
    def _get_node_roles(self, host: str):
        return self._cache.get(f'hosts.{host}.node.roles', [])

    def _get_pve_cluster_name(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.name', '')
    
    def _get_pve_cluster_initatitor(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.initatitor', '')
    
    def _get_pve_cluster_inventory(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.inventory', '')

    def _get_pve_cluster_hosts(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.hosts', [])

    def _get_pve_cluster_links(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.links', [])
    
    def _get_pve_cluster_link_primary(self, host: str):
        return self._cache.get(f'hosts.{host}.pve.cluster.link_primary', [])
    
    def _get_pve_clusters(self):
        return self._cache.get('pve.clusters', {})
    
    @staticmethod
    def _get_pve_cluster_validation_schema():
        return {

        }

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in ['init_role']:
            ret = {}
        elif op in ['init_host', 'finalise_role']:
            ret = {
                'play': {'type': 'dict', 'required': True, 'empty': False, 'allow_unknown': True},
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret