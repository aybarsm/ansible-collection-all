from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.network import Network

DOCUMENTATION = """
    name: role_network
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Network
    description:
      - Role Network
    options:
        op:
            description: Operation
            required: True
            type: string
            choices:
                interfaces_file: Interfaces File Content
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
        role = Network(kwargs.copy(), variables.copy(), self)
        
        return [role.get_result()]