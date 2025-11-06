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
        if op in ['role_data_init', 'host_data_init', 'role_data_consolidate']:
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret