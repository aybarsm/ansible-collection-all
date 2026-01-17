### BEGIN: Imports
import typing as t
import dataclasses as dt
import datetime, abc
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class BaseSentinel(abc.ABC):
    def __repr__(self) -> str:
        return self.to_repr()
     
    def __str__(self) -> str:
        return self.to_repr()

    @abc.abstractmethod
    def to_repr(self) -> str:
        pass

class _SentinelVoid(BaseSentinel):
    def to_repr(self) -> str:
        return '<<VOID>>'

class _SentinelStop(BaseSentinel):
    def to_repr(self) -> str:
        return '<<STOP>>'

@dt.dataclass(frozen=True)
@t.final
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