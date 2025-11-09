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
        is_pve = self.role._is(host, 'pve')
        is_deploy_tagged = self.role._run_tag('pve.deploy')
        is_deploy_cluster_tagged = self.role._run_tag('pve.cluster.deploy')

        if not is_pve or (not is_deploy_tagged and not is_deploy_cluster_tagged):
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
        certs_ = []
        if Validate.filled(node_):
            repos_ = self.role._pve_sh('get', f'nodes/{node_}/apt/repositories')
            certs_ = self.role._pve_sh('get', f'/nodes/{node_}/certificates/info')

        self.role._set('ret.pve.info._meta.node', node_)
        self.role._set('ret.pve.info.cluster', cluster_)
        self.role._set('ret.pve.info.version', version_)
        self.role._set('ret.pve.info.nodes', nodes_)
        self.role._set('ret.pve.info.repos', repos_)
        self.role._set('ret.pve.info.certs', certs_)