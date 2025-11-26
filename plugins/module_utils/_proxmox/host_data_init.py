import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Utils, Validate

class HostDataInit(Proxmox):
    def host_data_init(self) -> None:
        self.ret.set('host', self.host())
        self.ret.set('cfg', self.meta.get('role.cfg', {}))

        self._resolve_node_tags()
        self._resolve_pve_info()

    def _resolve_node_tags(self) -> None:
        node_roles = self.ret.get('cfg.node.roles', [])
        
        for role in ['pve', 'pbs', 'pmg', 'ceph', 'pve_cluster']:
            check = []
            if role not in ['pve_cluster']:
                check.append(role in node_roles)
            
            if role in ['ceph', 'pve_cluster']:
                check.append(self.ret.get('is.pve'))

                if role == 'pve_cluster':
                    check.append(self.ret.filled('cfg.pve_cluster.name'))
            
            self.ret.set(f'is.{role}', all(check))

    def _resolve_pve_info(self) -> None:
        if not self.is_node('pve') or not self._is_play_kind('deploy'):
            return
        
        
        
