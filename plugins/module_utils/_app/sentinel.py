### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc, xxhash, urllib.parse, random
from ansible_collections.aybarsm.all.plugins.module_utils._enum.datetime import FormatDateTime
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class _BaseSentinel(abc.ABC):
    def __repr__(self) -> str:
        return self.to_repr()
     
    def __str__(self) -> str:
        return self.to_repr()

    @abc.abstractmethod
    def to_repr(self) -> str:
        pass

class _SentinelVoid(_BaseSentinel):
    def to_repr(self) -> str:
        return '<<VOID>>'

class _SentinelStop(_BaseSentinel):
    def to_repr(self) -> str:
        return '<<STOP>>'

@dt.dataclass(frozen=True)
class Sentinel:
    ts: datetime.datetime = dt.field(init=False, default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    VOID: _SentinelVoid = dt.field(init=False, default_factory=_SentinelVoid)
    STOP: _SentinelStop = dt.field(init=False, default_factory=_SentinelStop)

    @property
    def UNSET(self) -> _SentinelVoid:
        return self.VOID
    
    @property
    def ABORT(self) -> _SentinelStop:
        return self.STOP
    
    def ts_(self, mod: t.Optional[str]) -> datetime.datetime | int | str:
        if not mod:
            return self.ts
        
        return FormatDateTime.make(mod).format(self.ts)
    
    @property
    def hash(self) -> str:
        return xxhash.xxh128_hexdigest(f'{str(id(self))}|{self.ts_('long')}')
    
    def play_id(self, vars: t.Mapping) -> dict[str, str]:
        play_hosts = vars.get('ansible_play_hosts_all', [])
        play_batch = vars.get('ansible_play_batch', [])

        return {
            'id': str(id(self)),
            'ph': 'N/A' if len(play_hosts) == 0 else ','.join(play_hosts),
            'if': vars.get('inventory_file', 'N/A'),
            'cf': vars.get('ansible_config_file', 'N/A'),
            'pbd': vars.get('playbook_dir', 'N/A'),
            'pbn': vars.get('ansible_play_name', 'N/A'),
            'pb': 'N/A' if len(play_hosts) == 0 else ','.join(play_batch),
            'ts': self.ts_('long'), #type: ignore[assignment]
        }
    
    def play_hash(self, vars: t.Mapping) -> str:
        ret = urllib.parse.urlencode(self.play_id(vars), encoding='utf-8')
        return urllib.parse.unquote(ret, encoding='utf-8')
    
    def rand(self, *seed: t.Any) -> str:
        seeds = [str(_) for _ in seed]
        seeds.extend([str(id(self)), str(self.ts_('long'))])
        random.shuffle(seeds)
        glue = str(random.choice(['!', '@', '$', '%', '^', '&', '*', '|', '-', '_', '+']))
        return xxhash.xxh128_hexdigest(glue.join(seeds))
    
    def __repr__(self) -> str:
        return f'<<SENTINEL[{self.hash}]>>'
    
    def __str__(self) -> str:
        return self.hash