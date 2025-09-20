from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

DOCUMENTATION = """
    name: var_dump
    author: aybarsm
    version_added: "0.0.1"
    short_description: Var Dump
    description:
      -  Var Dump
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        # ret = templar.template(json.loads(output), convert_bare=True, fail_on_undefined=False)
        return [Filter.to_safe_json(variables)]