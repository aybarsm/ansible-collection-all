### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.role_manager import RoleManager
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(RoleManager):
    def facts_zfs(self) -> None:
        ok = 'ok'