from __future__ import annotations
import os
from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.tools.lookup import Lookup

DOCUMENTATION = """
    name: blrm_play_init
    author: aybarsm
    version_added: "0.0.1"
    short_description: BLRM Play Init
    description:
      -  BLRM Play Init
    options:
        _terms:
            description: Selective data payload
            required: False
"""

RETURN = """
    _dict:
        description:
            - Str
        type: str
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        lookup = Lookup(data = {'terms': terms, 'variables': variables, 'kwargs': kwargs})
        return [lookup.play_hash()]