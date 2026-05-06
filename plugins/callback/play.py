### BEGIN: Imports
from __future__ import absolute_import, division, print_function
__metaclass__ = type
import typing as t
from multiprocessing import Process, Manager
import concurrent.futures, functools, pathlib, os
from ansible.plugins.callback import CallbackBase
from multiprocessing.managers import DictProxy
from ansible.playbook import Playbook
from ansible.executor.stats import AggregateStats
# from ansible_collections.aybarsm.all.plugins.module_utils._app.cache import Cache
from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_memory import CacheMemory
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, dump, sentinel, 
)
from ansible.utils.multiprocessing import context as AnsibleContext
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
    # manager: t.Optional[SyncManager] = None
    # storage: DictProxy[t.Any, t.Any]

    def __init__(self):
        # global shared_manager, shared_storage
        super(CallbackModule, self).__init__()
        sentinel().get_storage()
        # self.storage = sentinel().get_storage()
        
        # if not shared_manager:
        #     shared_manager = AnsibleContext.Manager()
        
        # if not shared_storage:
        #     shared_storage = shared_manager.dict()
    
    # @staticmethod
    # def __dump_stage(stage: str) -> None:
    #     dump({
    #         'stage': stage,
    #         'pid': str(os.getpid()),
    #         'ppid': str(os.getpid()),
    #     })
    
    # def v2_runner_on_start(self, host, task):
    #     self.__dump_stage('runner_on_start')

    def v2_playbook_on_start(self, playbook: Playbook):
        ok = 'ok'
        # self.manager = AnsibleContext.Manager()
        # self.manager.dict({})
        # cache = CacheMemory()
        # self.__dump_stage('playbook_on_start')
        
        # os.environ["AYBARSM_ALL_PID"] = str(os.getpid())
        # os.environ["AYBARSM_ALL_PPID"] = str(os.getppid())
        # dump({
        #     'type_module': type(playbook).__module__,
        #     'type_name': type(playbook).__name__,
        #     'plays': playbook.get_plays(),
        # })

    def v2_playbook_on_stats(self, stats: AggregateStats):
            sentinel().manager.shutdown()
    #     ret = {
    #         'stage': 'stats',
    #         'pid': os.environ.get('AYBARSM_ALL_PID', 'N/A'),
    #         'ppid': os.environ.get('AYBARSM_ALL_PPID', 'N/A'),
    #         'type_module': type(stats).__module__,
    #         'type_name': type(stats).__name__,
    #     }
        
    #     dump(ret)
        # cache = Cache()
        
        # path = pathlib.Path('/var/folders/cl/1dc5mhy97bd19_cqv_2q11gm0000gn/T/aybarsm_all_stats.txt')
        
        # if not path.exists():
        #     path.touch()
        
        # with path.open("a", encoding="utf-8") as f:
        #     f.writelines(f'[{str(from_ts(None, 'long'))}] :: {str(cache.path.absolute())}')
        
        # cache.destroy()