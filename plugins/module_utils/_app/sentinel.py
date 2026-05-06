### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc, xxhash, random, os, psutil, tempfile, pathlib
from multiprocessing.managers import DictProxy, SyncManager
from ansible.utils.multiprocessing import context as AnsibleContext
from ansible import constants as C
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, to_list, data_get, data_uniq, fsp, fs_write, fs_ensure_directory_exists,
)
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

shared_storage: t.Optional[DictProxy[t.Any, t.Any]] = None

def get_main_id() -> int:
    current = psutil.Process(os.getpid())
    pids: list[int] = []
    
    while current is not None:
        if current.name().lower() != 'python':
            break
        
        pids.append(current.pid)
        
        try:
            current = current.parent()
        except Exception as e:
            raise e
    
    if len(pids) == 0:
        raise RuntimeError('Unable to locate main process id')
    
    return pids[-1]

_SentinelMainPid = get_main_id()

@dt.dataclass(frozen=True)
class _Sentinel:
    tmp: str = dt.field(init=False, default_factory=lambda: str(C.DEFAULT_LOCAL_TMP)) #type: ignore[assignment]
    id: str = dt.field(init=False, default_factory=lambda: str(_SentinelMainPid))
    ts: datetime.datetime = dt.field(init=False, default_factory=lambda: datetime.datetime.fromtimestamp(psutil.Process(_SentinelMainPid).create_time(), tz=datetime.timezone.utc))
    manager: SyncManager = dt.field(init=False, default_factory=lambda: AnsibleContext.Manager())

    def __post_init__(self):
        pathlib.Path(self.tmp).mkdir(parents=True, exist_ok=True)

    @property
    def cache_path(self) -> str:
        return fsp(self.tmp, f'aybarsm_all_f{self.hash}.json')

    @property
    def VOID(self) -> str:
        return f'<<VOID[{self.hash}]>>'

    @property
    def UNSET(self) -> str:
        return self.VOID
    
    @property
    def STOP(self) -> str:
        return f'<<STOP[{self.hash}]>>'

    @property
    def ABORT(self) -> str:
        return self.STOP
    
    @property
    def DUMMY(self) -> str:
        return f'<<DUMMY[{self.hash}]>>'

    @property
    def PLACEHOLDER(self) -> str:
        return self.DUMMY
    
    def ts_(self, mod = None) -> t.Union[datetime.datetime, float, str]:
        return from_ts(self.ts, mod)
    
    @property
    def hash(self) -> str:
        return xxhash.xxh128_hexdigest(f'{self.id}|{str(self.ts_('long'))}')
    
    def rand(self, seed: str | int | float | t.Sequence[t.Union[str, int, float]] = []) -> str:
        seed = [str(item) for item in to_list(seed)]
        seed.extend([str(id(self)), str(self.ts_('long'))])
        random.shuffle(seed)
        glue = str(random.choice(['!', '@', '$', '%', '^', '&', '*', '|', '-', '_', '+']))
        return xxhash.xxh128_hexdigest(glue.join(seed))
    
    def __repr__(self) -> str:
        return f'<<SENTINEL[{self.hash}]>>'
    
    def __str__(self) -> str:
        return self.hash
    
    def get_storage(self) -> DictProxy[t.Any, t.Any]:
        global shared_storage
        
        if not shared_storage:
            shared_storage = self.manager.dict()
        
        return shared_storage
    
    def set_storage(self, value: DictProxy[t.Any, t.Any]) -> None:
        global shared_storage
        
        if not shared_storage:
            shared_storage = self.manager.dict()
        
        shared_storage = value
    
    def play_vars(
        self, 
        vars: t.Mapping[str, t.Any],
        /, 
    ) -> dict[str, t.Any]:
        return {
            'id': self.id,
            'ts': self.ts_('long_safe'),
            'hash': self.hash,
            'hosts': list(sorted(data_uniq(data_get(vars, 'ansible_play_hosts', [])))),
            'batch': list(sorted(data_uniq(data_get(vars, 'ansible_play_batch', [])))),
            'name': str(data_get(vars, 'ansible_play_name', '')),
            'inventory_file': str(data_get(vars, 'inventory_file', '')),
            'config_file': str(data_get(vars, 'ansible_config_file', '')),
            'playbook_dir': str(data_get(vars, 'playbook_dir', '')),
            'tags': {
                'run': list(sorted(data_uniq(data_get(vars, 'ansible_run_tags', [])))),
                'skip': list(sorted(data_uniq(data_get(vars, 'ansible_skip_tags', [])))),
            },
        }

Sentinel = _Sentinel()