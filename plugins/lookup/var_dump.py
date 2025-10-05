from __future__ import annotations
from ansible.plugins.lookup import LookupBase
import os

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
        return [{'pid': os.getpid()}]