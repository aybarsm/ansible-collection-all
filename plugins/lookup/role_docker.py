### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.docker import Docker
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: role_docker
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Docker
    description:
      - Role Docker
    options:
        op:
            description: Operation
            required: True
            type: string
            choices:
                facts_host: Host Facts
        config:
            description: Operation Config
            required: False
            type: dict
            default: {}
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        role = Docker(kwargs.copy(), variables.copy(), self)
        
        return [role.get_result()]