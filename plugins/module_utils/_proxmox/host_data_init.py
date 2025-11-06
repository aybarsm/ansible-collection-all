import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.channel import Channel

class HostDataInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        host = self.role.host()
        self.role.set_cache(Fluent(self.role.vars('proxmox__data.result', {})))

        self._resolve_pve(host)
    
    def _resolve_pve(self, host: str)-> None:
        if not self.role._is(host, 'pve'):
            return

        cluster_ = self.role._pve_sh('get', 'cluster/status')
        local = Data.first(
            cluster_,
            lambda entry: Validate.is_truthy(Data.get(entry, 'local')),
            default={},
        )

        node_ = Data.get(local, 'name')
        version_ = self.role._pve_sh('get', 'version')
        nodes_ = self.role._pve_sh('get', 'nodes')
        
        repos_ = []
        if Validate.filled(node_):
            repos_ = self.role._pve_sh('get', f'nodes/{node_}/apt/repositories')

        self.role._set('ret.pve.cluster', cluster_)
        self.role._set('ret.pve.node', node_)
        self.role._set('ret.pve.version', version_)
        self.role._set('ret.pve.nodes', nodes_)
        self.role._set('ret.pve.repos', repos_)