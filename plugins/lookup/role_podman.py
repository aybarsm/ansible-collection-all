### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    dump_, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.roles.podman import Podman
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: role_podman
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Podman
    description:
      - Role Podman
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
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        role = Podman(kwargs.copy(), variables.copy(), self)
        
        return [role.get_result()]