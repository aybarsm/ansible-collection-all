### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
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
        from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
        
        role = Role.make(
            name = kwargs.get('name', ''),
            args = kwargs.copy(),
            vars = variables.copy(),
            module = self,
        )

        return [{'result': role.ret}]

        # return [{'result': {
        #     'type_name': type(role).__name__,
        #     'type_module': type(role).__module__,
        # }}]
        
        # return [role.get_result()]