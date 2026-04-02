### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc, xxhash, random, os, psutil, tempfile, pathlib
from ansible import constants as C
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, to_list, data_get, data_uniq, fsp, fs_write, fs_ensure_directory_exists, 
)
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

@dt.dataclass(frozen=True)
class _Sentinel:
    id: str = dt.field(init=False, default_factory=lambda: str(pathlib.Path(C.DEFAULT_LOCAL_TMP).name))
    ts: datetime.datetime = dt.field(init=False, default_factory=lambda: datetime.datetime.fromtimestamp(psutil.Process(os.getppid()).create_time(), tz=datetime.timezone.utc))

    @property
    def cache_path(self) -> str:
        dir = tempfile.gettempdir()
        file = f'aybarsm_all_f{self.hash}.json'
        ret = fsp(dir, file)
        # fs_write(ret, '{}', overwrite=False, silent=True)
        return ret
        # from ansible import constants as C
        # dir = C.DEFAULT_LOCAL_TMP #type: ignore[assignment]
        # file = f'aybarsm_all_f{self.hash}.json'
        # ret = fsp(dir, file)
        # fs_ensure_directory_exists(dir)
        # fs_write(ret, '{}', overwrite=False, silent=True)
        # return ret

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