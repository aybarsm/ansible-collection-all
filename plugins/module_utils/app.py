### BEGIN: Imports
import typing as t
import types as tt
import typing_extensions as te
import dataclasses as dt
import annotated_types as at
import uuid, enum, re, datetime, hashlib, random, asyncio, inspect, time, pathlib, ipaddress, netaddr
import itertools, sys, abc, functools, os, keyword, operator, collections, copy, tempfile, base64, io
from ansible_collections.aybarsm.all.plugins.module_utils._app.main import App as BaseApp
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel as MainSentinel
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

### BEGIN: Types
T = t.TypeVar("T")
AnyT = t.TypeVar("AnyT", bound=type[t.Any])
EnumT = t.TypeVar("EnumT", bound="enum.Enum")
FlagT = t.TypeVar("FlagT", bound="enum.Flag")
# ENUMERATABLE = t.Union[list[T], tuple[T, ...], set[T], frozenset[T]]
ENUMERATABLE = t.Sequence[T]

MappingImmutable = tt.MappingProxyType
EventCallback = t.Callable[..., None]
WhenCallback = t.Callable[..., bool]

DataClassParams = t.Mapping[t.Literal['init', 'repr', 'eq', 'order', 'unsafe_hash', 'frozen', 'match_args', 'kw_only', 'slots', 'weakref_slot'], bool]
DataClassField = t.Union[str, tuple[str], tuple[str, type], tuple[str, type, t.Any]]
DataClassFields = ENUMERATABLE[DataClassField]

PositiveInt = t.Annotated[int, at.Gt(0)]
NegativeInt = t.Annotated[int, at.Lt(0)]
NonPositiveInt = t.Annotated[int, at.Le(0)]
NonNegativeInt = t.Annotated[int, at.Ge(0)]

PositiveFloat = t.Annotated[float, at.Gt(0)]
NegativeFloat = t.Annotated[float, at.Lt(0)]
NonPositiveFloat = t.Annotated[float, at.Le(0)]
NonNegativeFloat = t.Annotated[float, at.Ge(0)]

UniqueIdInt = PositiveInt
UniqueIdStr = str
UniqueIdUuid = uuid.UUID
UniqueAlias = str
### END: Types


class _App(BaseApp):
    Sentinel: MainSentinel = MainSentinel()

    def _post_init(self):
        self.meta['cache']['deneme'] = 'hebe'
    
    ### BEGIN: Support
    @property
    def Data(self):
        if not self.has('support.data'):
            from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
            self.data['support.data'] = Data()
        
        return self.data['support.data']
    
    @property
    def Validate(self):
        if not self.has('support.validate'):
            from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
            self.data['support.validate'] = Validate()
        
        return self.data['support.validate']
    ### END: Support

App = _App()