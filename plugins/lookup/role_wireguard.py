from __future__ import annotations
from typing import Mapping, Optional
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper
from ansible_collections.aybarsm.utils.plugins.module_utils.tool_fluent import Fluent
from ansible_collections.aybarsm.all.plugins.module_utils.roles.wireguard import Wireguard

DOCUMENTATION = """
    name: role_wireguard
    author: aybarsm
    version_added: "0.0.1"
    short_description: Role - Wireguard
    description:
      - Role Wireguard
    options:
        op:
            description: Operation
            required: True
            type: string
            choices:
                conf_file: Conf File Content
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
        role = Wireguard(kwargs.copy(), variables.copy())
        
        return [role.get_result(self)]