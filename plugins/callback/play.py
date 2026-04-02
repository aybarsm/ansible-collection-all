### BEGIN: Imports
from __future__ import absolute_import, division, print_function
__metaclass__ = type
import pathlib
from ansible.plugins.callback import CallbackBase
from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_file import Cache
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = '''
    name: play
    type: notification
    short_description: Executes custom actions on playbook start and end.
    description:
      - A custom callback plugin inside the aybarsm.all collection.
      - Triggers specific outputs or actions when a playbook begins and when it finishes returning stats.
    requirements:
      - None
'''

class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = 'notification'
    CALLBACK_NAME = 'aybarsm.all.play'
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self):
        super(CallbackModule, self).__init__()

    # def v2_playbook_on_start(self, playbook):
        

    def v2_playbook_on_stats(self, stats):
        cache = Cache()
        
        path = pathlib.Path('/var/folders/cl/1dc5mhy97bd19_cqv_2q11gm0000gn/T/aybarsm_all_stats.txt')
        
        if not path.exists():
            path.touch()
        
        with path.open("a", encoding="utf-8") as f:
            f.writelines(f'[{str(from_ts(None, 'long'))}] :: {str(cache.path.absolute())}')
        
        cache.destroy()