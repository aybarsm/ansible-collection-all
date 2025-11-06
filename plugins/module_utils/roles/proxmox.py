import re, json, base64
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible.playbook.task import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Validate, Fluent, Helper

class Proxmox(RoleManager):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)

    def get_result(self, module: ActionBase):
        self.set_action_module(module)

        op_name = self.op('')
        if Validate.has_method(self, op_name):
            getattr(self, op_name)()

        if self.is_cache_loaded():
            self.cache.save()

        return self._('ret', {})

    def role_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_init import RoleInit
        RoleInit(self).run()
            
    def host_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_init import HostInit
        HostInit(self).run()

    def _pve_sh(self, **kwargs):
        extract = kwargs.pop('extract', '')

        exec_args = {
            'module_name': 'aybarsm.utils.pve_sh',
            'module_args': Data.pop(kwargs, 'method', 'endpoint', 'args'),
        }

        exec_args = Data.combine(kwargs, exec_args, recursive=True)
        
        ret = self._exec_module(**exec_args)

        if Validate.filled(extract):
            return Data.get(ret, extract)
        
        return ret

    def _play_hash(self):
        return self.cache.get('play.id.hash')
    
    def _get_host_cfg(self, host: str)-> Fluent:
        return Fluent(self.cache.get(f"hosts.{host}.cfg", {}))
    
    def _is(self, host: str, of: str):
        return Validate.truthy(self.cache.get(f'hosts.{host}.is.{of}'))
    
    def _get_node_hostname(self, host: str):
        return self.cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_domain(self, host: str):
        return self.cache.get(f'hosts.{host}.node.hostname', '')
    
    def _get_node_fqdn(self, host: str):
        return self.cache.get(f'hosts.{host}.node.fqdn', '')
    
    def _get_node_ssh_port(self, host: str):
        return self.cache.get(f'hosts.{host}.node.ssh_port')
    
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
    
    def _get_pve_clusters(self):
        return self.cache.get('pve.clusters', {})
    
    @staticmethod
    def _get_pve_cluster_validation_schema():
        return {

        }

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in ['role_init', 'host_init', 'role_cache', 'debug']:
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret