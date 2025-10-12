from __future__ import annotations
from ansible.plugins.lookup import LookupBase
import os

DOCUMENTATION = """
    name: wg_conf
    author: aybarsm
    version_added: "0.0.1"
    short_description: Wireguard Config
    description:
      - Wireguard Config
    options:
        config:
            description: Wireguard interface config
            required: True
            type: dict
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        return [{'pid': os.getpid()}]