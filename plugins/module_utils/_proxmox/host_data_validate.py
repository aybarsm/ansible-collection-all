from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validator
# from ansible_collections.aybarsm.all.plugins.module_utils.constants.roles.proxmox import __VALIDATOR_SCHEMAS

class HostDataValidate:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self, host: str)-> dict:
        schema = {
            'node': self._get_node_schema(host),
        }
        document = {}


        if self.role._is(host, 'pve'):
            schema['pve'] = self._get_pve_schema(host)
            document['pve'] = self._get_pve_document(host)

        Helper.dump({'host': host, 'schema': schema, 'document': document})
        return {'schema': schema, 'document': document}

    def _get_node_schema(self, host: str)-> dict:
        ret = __VALIDATOR_SCHEMAS['node']

        return ret

    def _get_pve_schema(self, host: str)-> dict:
        ret = __VALIDATOR_SCHEMAS['pve']
        ret['repositories']['allowed'] = self.role._get_host_pve(host, 'info.repos.standard-repos', [])
        ret['repositories']['allowed'] = Data.pluck(ret['repositories']['allowed'], 'handle')

        return ret

    def _get_pve_document(self, host: str)-> dict:
        return {
            'repositories': self.role._get_host_cfg(host, 'pve_repositories', [])
        }