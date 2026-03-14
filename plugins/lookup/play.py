### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: play
    author: aybarsm
    version_added: "0.0.1"
    short_description: Play - Action
    description:
      - Play Action
    options:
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
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch

        ret = {}
        op = str(kwargs.get('op', '')).strip()
        config = dict(kwargs.get('config', {}))

        if op == '':
            match = ModeMatch.make(config.get('match', 'any'))
        else:
            raise ValueError(f'Unknown Operation: {op}')
        
        return [{'result': ret}]