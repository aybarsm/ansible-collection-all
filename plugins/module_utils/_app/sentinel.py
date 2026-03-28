### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc, xxhash, urllib.parse, random
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import from_ts, to_list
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

@dt.dataclass(frozen=True)
class _Sentinel:
    ts: datetime.datetime = dt.field(init=False, default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    VOID: _SentinelVoid = dt.field(init=False, default_factory=_SentinelVoid)
    STOP: _SentinelStop = dt.field(init=False, default_factory=_SentinelStop)
    DUMMY: _SentinelDummy = dt.field(init=False, default_factory=_SentinelDummy)

    @property
    def UNSET(self) -> _SentinelVoid:
        return self.VOID
    
    @property
    def ABORT(self) -> _SentinelStop:
        return self.STOP
    
    @property
    def PLACEHOLDER(self) -> _SentinelDummy:
        return self.DUMMY
    
    def ts_(self, mod: t.Optional[t.Literal['raw', 'string', 'long', 'safe', 'long_safe', 'timestamp', 'asn1']] = None) -> datetime.datetime | int | str:
        return from_ts(self.ts, mod)
    
    @property
    def id(self) -> str:
        return str(id(self))
    
    @property
    def id_ts(self) -> str:
        return str(self.ts_('long'))
    
    @property
    def hash(self) -> str:
        return xxhash.xxh128_hexdigest(f'{self.id}|{self.id_ts}')
    
    def play_vars(
        self, 
        *, 
        play_hosts: t.Sequence[str] = [],
        play_batch: t.Sequence[str] = [],
        play_name: str = 'N/A',
        inventory_file: str = 'N/A',
        config_file: str = 'N/A',
        playbook_dir: str = 'N/A',
    ) -> dict[str, str]:
        play_hosts = sorted(to_list(play_hosts))
        play_batch = sorted(to_list(play_batch))
        
        return {
            'id': self.id,
            'ts': self.id_ts,
            'hash': self.hash,
            'hosts': 'N/A' if len(play_hosts) == 0 else ','.join(play_hosts),
            'batch': 'N/A' if len(play_hosts) == 0 else ','.join(play_batch),
            'name': play_name,
            'inventory_file': inventory_file,
            'config_file': config_file,
            'playbook_dir': playbook_dir,
        }
    
    def play_vars_encoded(
        self, 
        *, 
        play_hosts: t.Sequence[str] = [],
        play_batch: t.Sequence[str] = [],
        play_name: str = 'N/A',
        inventory_file: str = 'N/A',
        config_file: str = 'N/A',
        playbook_dir: str = 'N/A',
    ) -> str:
        play_vars_kwargs = self.play_vars(
            play_hosts=play_hosts,
            play_batch=play_batch,
            play_name=play_name,
            inventory_file=inventory_file,
            config_file=config_file,
            playbook_dir=playbook_dir,
        )
        return urllib.parse.unquote(urllib.parse.urlencode(self.play_vars(**play_vars_kwargs), encoding='utf-8'), encoding='utf-8')
    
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