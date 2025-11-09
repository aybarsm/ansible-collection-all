import re, json, base64
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible.playbook.task import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Validate, Fluent, Helper, Str

class Proxmox(RoleManager):
    _CONF = {
        'markers': {
            'sshd_config': 'Proxmox SSH Daemon Configuration (managed by ansible)',
            'secure_sshd': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
            'pve': {
                'cluster': {
                    'hosts_file_adjusted': 'Proxmox PVE Adjusted Hosts File Configuration (managed by ansible)',
                    'hosts_file_cluster': 'Proxmox PVE Cluster Hosts File Configuration (managed by ansible)',
                    'ssh_config': 'Proxmox PVE Cluster SSH Client Configuration (managed by ansible)',
                    'sshd_config': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
                }
            },
        },
        'type_role_cfg': {
            'node_roles': 'iterable',
            'node_secure_sshd': 'truthy',
            'node_secure_sshd_config_lines': 'iterable',
            'node_ssh_port': 'int',
            'enterprise': 'truthy',
        },
        'default_role_cfg': [
            'node_ssh_port', 
            'node_secure_sshd', 
            'node_secure_sshd_config_lines',
            'node_path_sshd_config', 
            'enterprise'
        ],
        'tags': [
            'deploy', 
            'pve::cluster::deploy', 
            'pve::deploy'
        ],
    }

    def role_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_init import RoleDataInit
        RoleDataInit(self).run()
            
    def host_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_init import HostDataInit
        HostDataInit(self).run()
    
    def role_data_consolidate(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_consolidate import RoleDataConsolidate
        RoleDataConsolidate(self).run()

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
        if not Validate.is_json_string(ret):
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: Invalid json string: {ret}')
        
        return json.loads(ret)

    def _play_hash(self):
        return self.cache.get('play.id.hash')
    
    def _get_host_cfg(self, host: str)-> Fluent:
        return Fluent(self.cache.get(f"hosts.{host}.cfg", {}))
    
    def _is(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.is.{of}'))
    
    def _has(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.has.{of}'))
    
    def _run_tag(self, *args):
        for tag_ in args:
            tag_key = self._get_play_run_tag_key(tag_)
            if Validate.truthy(self.cache.get(f'play.tags.{tag_key}')):
                return True

        return False
    
    def _get_node(self, host: str, key: str, default = None):
        return self.cache.get(f'hosts.{host}.node.{key}', default)
    
    def _get_node_hostname(self, host: str):
        return self.cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_domain(self, host: str):
        return self.cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_fqdn(self, host: str):
        return self.cache.get(f'hosts.{host}.node.fqdn', '')
    
    def _get_node_ssh_port(self, host: str):
        return self.cache.get(f'hosts.{host}.node.ssh_port')
    
    def _get_node_pub_key(self, host: str):
        return self.cache.get(f'hosts.{host}.node.pub_key')
    
    def _get_node_roles(self, host: str):
        return self.cache.get(f'hosts.{host}.node.roles', [])

    def _get_pve_cluster_name(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.name', '')
    
    def _get_pve_cluster_initatitor(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.initatitor', '')
    
    def _get_pve_cluster_inventory(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.inventory', '')

    def _get_pve_cluster_hosts(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.hosts', [])

    def _get_pve_cluster_links(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.links', [])
    
    def _get_pve_cluster_link_primary(self, host: str):
        return self.cache.get(f'hosts.{host}.pve.cluster.link_primary', [])
    
    def _get_pve_cluster(self, host: str, key: str, default: Any = None):
        key = key.strip().strip('.').strip()
        target_key = f'hosts.{host}.pve.cluster'
        if Validate.filled(key):
            target_key += f'.{key}'
        return self.cache.get(target_key, default)
    
    def _get_cfg(self, host: str, key: str, default: Any = None):
        key = key.strip().strip('.').strip()
        target_key = f'hosts.{host}.cfg'
        if Validate.filled(key):
            target_key += f'.{key}'
        return self.cache.get(target_key, default)
    
    def _get_pve(self, host: str, key: str, default: Any = None):
        key = key.strip().strip('.').strip()
        target_key = f'hosts.{host}.pve'
        if Validate.filled(key):
            target_key += f'.{key}'
        return self.cache.get(target_key, default)
    
    def _get_pve_clusters(self):
        return self.cache.get('pve.clusters', {})
    
    def _get_pve_cluster(self, cluster: str, key: str = '', default = None):
        target_key = f'pve.clusters.{cluster}'
        if Validate.filled(key):
            target_key += f'.{key}'
        return self.cache.get(target_key, default)
    
    def _get_pve_sh_endpoint(self, host: str, endpoint: str)-> str:
        for stub in ['node']:
            stub_val = self._get_pve(host, f'info._meta.{stub}')
            if Validate.filled(stub_val):
                endpoint = endpoint.replace(f'{{{stub}}}', Helper.to_text(stub_val))
        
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
        if module == 'aybarsm.utils.pve_sh':
            kwargs['method'] = str(kwargs['method']).lower()
            kwargs['endpoint'] = self._get_pve_sh_endpoint(host, kwargs['endpoint'])
            if Validate.filled(kwargs.get('args'), type='str'):
                kwargs['args'] = Str.start(str(kwargs['args']), '--')
            elif Validate.filled(kwargs.get('args'), type='iterable'):
                new_args = []
                for arg in kwargs.get('args', []):
                    new_args.append(Str.start(str(arg).strip(), '--'))
                
                kwargs['args'] = ' '.join(new_args)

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
        return re.sub(r'\:+', ':', tag_).replace(':', '.')
    
    @staticmethod
    def _get_pve_cluster_validation_schema():
        return {

        }

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in ['role_data_init', 'host_data_init', 'role_data_consolidate', 'debug']:
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret