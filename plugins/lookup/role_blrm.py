### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.blrm import Blrm
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: role_blrm
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - BLRM
    description:
      - Role Blrm
    options:
        op:
            description: Operation
            required: True
            type: string
            choices:
                facts_common: Common Facts
                facts_host: Host Facts
                play_meta: Play Meta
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
        role = Blrm(kwargs.copy(), variables.copy(), self)
        
        return [role.get_result()]