### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible.errors import LookupError
from ansible_collections.aybarsm.all.plugins.module_utils.roles.podman import Podman
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: role_op
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Operation
    description:
      - Role Operation
    options:
        name:
            description: Role Name
            required: True
            type: string
        op:
            description: Operation Name
            required: True
            type: string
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

        role_name = kwargs.get('name')
        if role_name == 'podman':
            return Podman.make(kwargs.copy(), variables.copy(), self).get_result()
        
        return [{'result': {}}]