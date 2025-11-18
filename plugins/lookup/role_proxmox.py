from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox as RoleProxmox

DOCUMENTATION = """
    name: role_proxmox
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Proxmox
    description:
      - Role Proxmox
    options:
        op:
            description: Operation
            required: True
            type: string
            choices:
                host_actions: Query Host Actions
        config:
            description: Operation Config
            required: True
            type: dict
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        role = RoleProxmox(kwargs.copy(), variables.copy(), self)
        
        return [role.get_result()]