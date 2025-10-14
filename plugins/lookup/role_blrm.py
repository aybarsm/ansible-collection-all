from __future__ import annotations
from typing import Mapping, Optional
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent
from ansible_collections.aybarsm.all.plugins.module_utils.roles.blrm import Blrm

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
        config:
            description: Operation Config
            required: True
            type: dict
"""

# data_path:
#     description: BLRM Data Json File Path
#     required: True
#     type: string
# vars_suffixes:
#     description: BLRM Multi level variable suffixes
#     type: list
#     elements: string
#     required: False
# vars_config:
#     description: BLRM Multi level variables config
#     required: False
#     type: list
#     elements: dict

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        ret = {}
        role = Blrm(kwargs.copy(), variables.copy())

        if role.is_op('facts_common'):
            ret = role.facts_common()

        return [ret]