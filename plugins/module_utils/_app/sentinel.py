### BEGIN: Imports
import typing as t
import typing_extensions as te
import dataclasses as dt
import datetime, abc, xxhash, urllib.parse, random, os, psutil
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, to_list, data_get, data_uniq, data_combine, 
)
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class _BaseSentinelObject(abc.ABC):
    def __repr__(self) -> str:
        return self.to_repr()
     
    def __str__(self) -> str:
        return self.to_repr()
    
    def to_ansible(self) -> str:
        return self.to_repr()

    @abc.abstractmethod
    def to_repr(self) -> str:
        pass

class _SentinelVoid(_BaseSentinelObject):
    def to_repr(self) -> str:
        return '<<VOID>>'

class _SentinelStop(_BaseSentinelObject):
    def to_repr(self) -> str:
        return '<<STOP>>'

class _SentinelDummy(_BaseSentinelObject):
    def to_repr(self) -> str:
        return '<<DUMMY>>'

@dt.dataclass(init=True, frozen=True, kw_only=True)
class _SentinelPlay:
    id: str = dt.field(init=True)
    ts: str = dt.field(init=True)
    hash: str = dt.field(init=True)
    hosts: frozenset[str] = dt.field(init=True)
    batch: frozenset[str] = dt.field(init=True)
    name: str = dt.field(init=True)
    inventory_file: str = dt.field(init=True)
    config_file: str = dt.field(init=True)
    playbook_dir: str = dt.field(init=True)

    @classmethod
    def make(
        cls, 
        vars: t.Mapping[str, t.Any],
        /,
    ) -> te.Self:
        kwargs = {
            'id': Sentinel.id,
            'ts': Sentinel.id_ts,
            'hash': Sentinel.hash,
            'hosts': frozenset(set(list(data_get(vars, 'ansible_play_hosts', [])))),
            'batch': frozenset(set(list(data_get(vars, 'ansible_play_batch', [])))),
            'name': set(data_get(vars, 'ansible_play_name', [])),
            'inventory_file': set(data_get(vars, 'inventory_file', [])),
            'config_file': set(data_get(vars, 'ansible_config_file', [])),
            'playbook_dir': set(data_get(vars, 'playbook_dir', [])),
        }

        return cls(**kwargs)

@dt.dataclass(frozen=True)
class _Sentinel:
    id: str = dt.field(init=False, default_factory=lambda: str(os.getppid()))
    ts: datetime.datetime = dt.field(init=False, default_factory=lambda: datetime.datetime.fromtimestamp(psutil.Process(os.getppid()).create_time(), tz=datetime.timezone.utc))
    VOID: _SentinelVoid = dt.field(init=False, default_factory=_SentinelVoid)
    STOP: _SentinelStop = dt.field(init=False, default_factory=_SentinelStop)
    DUMMY: _SentinelDummy = dt.field(init=False, default_factory=_SentinelDummy)
    PLAY: _SentinelPlay = dt.field(init=False)

    @property
    def UNSET(self) -> _SentinelVoid:
        return self.VOID
    
    @property
    def ABORT(self) -> _SentinelStop:
        return self.STOP
    
    @property
    def PLACEHOLDER(self) -> _SentinelDummy:
        return self.DUMMY
    
    def ts_(self, mod = None) -> t.Union[datetime.datetime, float, str]:
        return from_ts(self.ts, mod)
    
    @property
    def hash(self) -> str:
        return xxhash.xxh128_hexdigest(f'{self.id}|{str(self.ts_('long'))}')
    
    # def get_play(self, vars: t.Mapping[str, t.Any]) -> _SentinelPlay:
    #     if not self.PLAY:
    #         object.__setattr__(self, 'PLAY', _SentinelPlay.make(vars))
        
    #     return self.PLAY

    @staticmethod
    def play_hash(vars: t.Mapping[str, t.Any], /,) -> str:
        parts = [
            ','.join(list(sorted(to_list(data_get(vars, 'ansible_play_hosts', []))))),
            ','.join(list(sorted(to_list(data_get(vars, 'ansible_play_batch', []))))),
            str(data_get(vars, 'ansible_play_name', '')),
            str(data_get(vars, 'inventory_file', '')),
            str(data_get(vars, 'ansible_config_file', '')),
            str(data_get(vars, 'playbook_dir', '')),
            str(os.getppid())
        ]
        
        return xxhash.xxh128_hexdigest('|'.join(parts))
    
    def play_vars(
        self, 
        vars: t.Mapping[str, t.Any],
        /, 
    ) -> dict[str, t.Any]:
        play_hosts = list(sorted(to_list(data_get(vars, 'ansible_play_hosts', []))))
        play_batch = list(sorted(to_list(data_get(vars, 'ansible_play_batch', []))))
        
        ret: dict[str, t.Any] = {
            'id': self.id,
            'ts': self.ts_('long_safe'),
            'hash': self.hash,
            'hosts': ','.join(play_hosts),
            'batch': ','.join(play_batch),
            'name': str(data_get(vars, 'ansible_play_name', '')),
            'inventory_file': str(data_get(vars, 'inventory_file', '')),
            'config_file': str(data_get(vars, 'ansible_config_file', '')),
            'playbook_dir': str(data_get(vars, 'playbook_dir', '')),
        }

        # ret['encoded'] = urllib.parse.unquote(urllib.parse.urlencode(ret, encoding='utf-8'), encoding='utf-8')

        ret['raw'] = {
            'hosts': play_hosts,
            'batch': play_batch,
        }
        ret['tags'] = {
            'run': data_uniq(data_get(vars, 'ansible_run_tags', [])),
            'skip': data_uniq(data_get(vars, 'ansible_skip_tags', [])),
        }
        
        return ret
    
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

Sentinel = _Sentinel()