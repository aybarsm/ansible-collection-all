import re
from typing import Mapping, Iterable, Literal
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class RoleDataConsolidate(Proxmox):
    def role_data_consolidate(self) -> None:
        return