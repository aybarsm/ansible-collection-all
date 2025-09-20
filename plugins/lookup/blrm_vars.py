from __future__ import annotations
import os
from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

DOCUMENTATION = """
    name: blrm_vars
    author: aybarsm
    version_added: "0.0.1"
    short_description: BLRM Vars
    description:
      -  BLRM Vars
    options:
        _terms:
            description: Selective data payload
            required: False
"""

RETURN = """
    _dict:
        description:
            - Dict
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        variables = Filter.to_safe_json(variables)
        # Helper.dump(variables, expand_all = True)
        # if Validate.blank(variables):
        #     variables = getattr(self._templar, '_available_variables', {})
        
        # variables = dict(variables)
        return [{'dump': variables}]