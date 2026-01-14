### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, re, netaddr, 
    to_text, raise_if, filled, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(Manager):
    def facts_host(self):
        self.ret.reset({
            'cfg': self._resolve_role_cfg(),
        })
        
        if self.tag_eligible('configure', 'deploy'):
            self.ret.set(
                'cfg._meta.auth.sudoers',
                App.Data.filter_index(
                    self.host_vars('', 'auth__facts.cfg.sudoers', []), 
                    lambda item: str(item.get('name', '')).startswith('podman-')
                )
            )

            zpool, zfs, zfs_delegate_admin = [], [], []
            zfs_fsnames = App.Data.pluck(
                self.ret.get('cfg.config_storage', []),
                'content.storage\\.options\\.zfs.fsname',
                when=lambda item: App.Data.get(item, 'content.storage.driver') == 'zfs',
                filled=True,
                unique=True,
            )
            
            if filled(zfs_fsnames):
                zpool = App.Data.filter_index(
                    self.host_vars('', 'fs__facts.cfg.zpool', []), 
                    lambda item: item.get('name', '') in zfs_fsnames or App.Validate.Data.Str.matches(zfs_fsnames, App.Convert.To.regex(['^', f'{str(item.get('name', '')).strip('/')}/', '.*']))
                )

                zfs = App.Data.filter_index(
                    self.host_vars('', 'fs__facts.cfg.zfs', []), 
                    lambda item: item.get('name', '') in zfs_fsnames
                )

                zfs_delegate_admin = App.Data.filter_index(
                    self.host_vars('', 'fs__facts.cfg.zfs_delegate_admin', []), 
                    lambda item: item.get('name', '') in zfs_fsnames
                )
            
            self.ret.set('cfg._meta.zfs.fsnames', zfs_fsnames)
            self.ret.set('cfg._meta.fs.zpool', set(zpool))
            self.ret.set('cfg._meta.fs.zfs', set(zfs))
            self.ret.set('cfg._meta.fs.zfs_delegate_admin', set(zfs_delegate_admin))

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
        return {}