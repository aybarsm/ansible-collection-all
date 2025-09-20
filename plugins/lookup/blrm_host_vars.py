from __future__ import annotations
from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.tools.lookup import Lookup

DOCUMENTATION = """
    name: blrm_play_vars
    author: aybarsm
    version_added: "0.0.1"
    short_description: BLRM Play Vars
    description:
      -  BLRM Play Vars
    options:
        play_hash:
            description: Play hash to load
            required: True
            type: string
"""

RETURN = """
    _dict:
        description:
            - Dict
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        lookup = Lookup(play_hash = kwargs.get('play_hash', ''))
        return [{'meta': lookup.meta()}]