### BEGIN: Imports
import enum
from ansible_collections.aybarsm.all.plugins.module_utils.support.enum import t, BaseEnum
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ModeCompare(BaseEnum["ModeCompare"], enum.StrEnum):
    STRICT = enum.auto()
    LOOSE = enum.auto()
    VERY_LOOSE = enum.auto()

class ModeMatch(BaseEnum["ModeMatch"], enum.StrEnum):
    ALL = enum.auto()
    ANY = enum.auto()

    def early(self, result: bool) -> t.Optional[bool]:
        if result == True and self == ModeMatch.ANY:
            return True
        elif result == False and self == ModeMatch.ALL:
            return False
        
        return None
    
    def final(self) -> bool:
        return False if self == ModeMatch.ANY else True

class ModeFilter(BaseEnum["ModeFilter"], enum.StrEnum):
    SELECT = enum.auto()
    DISCARD = enum.auto()
    FILTER = SELECT
    REJECT = DISCARD
    MATCHES = SELECT
    NOT_MATCHES = DISCARD

class ModeResult(BaseEnum["ModeResult"], enum.StrEnum):
    ALL = enum.auto()
    FIRST = enum.auto()
    LAST = enum.auto()

class ModePredicate(BaseEnum["ModePredicate"], enum.StrEnum):
    CALLABLE = enum.auto()
    MAP = enum.auto()
    SEQ = enum.auto()
    UNKNOWN = enum.auto()
    SEQUENCE = SEQ
    MAPPING = MAP

    @staticmethod
    def resolve(predicate: t.Any) -> "ModePredicate":
        if callable(predicate):
            return ModePredicate.CALLABLE
        elif isinstance(predicate, t.Mapping):
            return ModePredicate.MAP
        elif not isinstance(predicate, (str, bytes)) and isinstance(predicate, t.Sequence):
            return ModePredicate.SEQ
        else:
            return ModePredicate.UNKNOWN

class ModeCollection(BaseEnum["ModeCollection"], enum.StrEnum):
    MAP = enum.auto()
    SEQ = enum.auto()
    UNKNOWN = enum.auto()
    SEQUENCE = SEQ
    MAPPING = MAP

    @staticmethod
    def resolve(predicate: t.Any) -> "ModeCollection":
        if isinstance(predicate, t.Mapping):
            return ModeCollection.MAP
        elif not isinstance(predicate, (str, bytes)) and isinstance(predicate, t.Sequence):
            return ModeCollection.SEQ
        else:
            return ModeCollection.UNKNOWN
    
    def default(self, *defaults: t.Any) -> t.Any:
        for default in defaults:
            if default != Sentinel.UNSET:
                return default
        
        if self == self.MAP:
            return {}
        elif self == self.SEQ:
            return []
        else:
            return None

class ModeReturns(BaseEnum["ModeReturns"], enum.StrEnum):
    VALUE = enum.auto()
    KEY = enum.auto()
    BOTH = enum.auto()
    VAL = VALUE
    INDEX = KEY

    @staticmethod
    def default(data: t.Any) -> t.Any:
        if isinstance(data, t.Mapping):
            return {}
        elif not isinstance(data, (str, bytes)) and isinstance(data, t.Sequence):
            return []
        else:
            return None
    
    def result(self, value: t.Any, key: t.Any) -> t.Any:
        if self == self.VALUE:
            return value
        elif self == self.KEY:
            return key
        else:
            return {key: value}

class ModeLookup(BaseEnum["ModeLookup"], enum.StrEnum):
    ANY = enum.auto()
    VALUE = enum.auto()
    KEY = enum.auto()
    VAL = VALUE
    INDEX = KEY
    
    def contains(self, value: t.Any, key: t.Any) -> list[t.Any]:
        ret = []
        if self in [self.VALUE, self.ANY]:
            ret.append(value)
        
        if self in [self.KEY, self.ANY]:
            ret.append(key)
        
        return ret
    
    def search_in(self, predicate: t.Any) -> list[t.Any]:
        from pydash import keys as pydash_keys
        ret = []
        if self in [self.VALUE, self.ANY]:
            ret.extend(pydash_keys(predicate))
        
        if self in [self.KEY, self.ANY]:
            ret.extend(pydash_keys(predicate))
        
        return ret

class ModeEnumeratableMerge(BaseEnum["ModeEnumeratableMerge"], enum.StrEnum):
    REPLACE = enum.auto()
    APPEND = enum.auto()
    PREPEND = enum.auto()
    APPEND_RP = enum.auto()
    PREPEND_RP = enum.auto()

class ModeSeqInsert(BaseEnum["ModeSeqInsert"], enum.StrEnum):
    APPEND = enum.auto()
    PREPEND = enum.auto()

class ModeSeqInsertKind(BaseEnum["ModeSeqInsertKind"], enum.StrEnum):
    ADD = enum.auto()
    EXTEND = enum.auto()