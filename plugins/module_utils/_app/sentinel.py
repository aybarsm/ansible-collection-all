### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc, xxhash, urllib.parse, random
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class _BaseSentinelObject(abc.ABC):
    def __repr__(self) -> str:
        return self.to_repr()
     
    def __str__(self) -> str:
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
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        return Convert.from_ts(self.ts, mod)
    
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
        return urllib.parse.unquote(urllib.parse.urlencode(self.play_id(vars), encoding='utf-8'), encoding='utf-8')
    
    def rand(self, seed: str | int | float | t.Sequence[t.Union[str, int, float]] = []) -> str:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        seed = [str(item) for item in Convert.to_enumeratable(seed)]
        seed.extend([str(id(self)), str(self.ts_('long'))])
        random.shuffle(seed)
        glue = str(random.choice(['!', '@', '$', '%', '^', '&', '*', '|', '-', '_', '+']))
        return xxhash.xxh128_hexdigest(glue.join(seed))
    
    def __repr__(self) -> str:
        return f'<<SENTINEL[{self.hash}]>>'
    
    def __str__(self) -> str:
        return self.hash

Sentinel = _Sentinel()