### BEGIN: Imports
import typing as t
import types as tt
import typing_extensions as te
import dataclasses as dt
import annotated_types as at
import uuid, enum, re, datetime, hashlib, random, asyncio, inspect, time, pathlib, ipaddress, netaddr
import itertools, sys, abc, functools, os, keyword, operator, collections, copy, tempfile, base64, io
from ansible_collections.aybarsm.all.plugins.module_utils._app.main import App as BaseApp
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel as BaseSentinel
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

### BEGIN: Types
T = t.TypeVar("T")
P = t.ParamSpec("P")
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
    ### BEGIN: Essentials
    @property
    def Sentinel(self) -> "_AppSentinel":
        if not self.has('essential.sentinel'):
            self.data['essential.sentinel'] = _AppSentinel()

        return self.data['essential.sentinel']
    
    @property
    def Conf(self) -> "_AppConf":
        if not self.has('essential.conf'):
            from ansible_collections.aybarsm.all.plugins.module_utils._app.constants import CONF
            self.data['essential.conf'] = _AppConf(CONF)

        return self.data['essential.conf']
    ##### END: Essentials

    # Sentinel: MainSentinel = MainSentinel()
    # Conf: "_AppConf"

    # def _post_init(self):
    #     from ansible_collections.aybarsm.all.plugins.module_utils._app.constants import CONF
    #     self.Conf = _AppConf(CONF)
    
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

    ### BEGIN: Helpers
    def blank(self, *args, **kwargs) -> bool:
        return self.Validate.blank(*args, **kwargs)
    
    def filled(self, *args, **kwargs) -> bool:
        return self.Validate.filled(*args, **kwargs)
    ### END: Helpers

App = _App()

### BEGIN: Sentinel
@t.final
class _AppSentinel(BaseSentinel):
    pass
    # def ts_(self, mod: t.Optional[str]) -> datetime.datetime | int | str:
    #     if not mod:
    #         return self.ts
        
    #     return App.Factory.ts(mod, self.ts)
    
    # @property
    # def hash(self) -> str:
    #     return App.Xxhash.xxh128_hexdigest(f'{str(id(self))}|{self.ts_('long')}')
    
    # def play_id(self, vars: t.Mapping) -> dict[str, str]:
    #     play_hosts = vars.get('ansible_play_hosts_all', [])
    #     play_batch = vars.get('ansible_play_batch', [])

    #     return {
    #         'id': str(id(self)),
    #         'ph': 'N/A' if len(play_hosts) == 0 else ','.join(play_hosts),
    #         'if': vars.get('inventory_file', 'N/A'),
    #         'cf': vars.get('ansible_config_file', 'N/A'),
    #         'pbd': vars.get('playbook_dir', 'N/A'),
    #         'pbn': vars.get('ansible_play_name', 'N/A'),
    #         'pb': 'N/A' if len(play_hosts) == 0 else ','.join(play_batch),
    #         'ts': self.ts_('long'), #type: ignore[assignment]
    #     }
    
    # def play_hash(self, vars: t.Mapping) -> str:
    #     return App.Convert.To.url_encoded(self.play_id(vars), unquote=True, encoding='utf-8')
    
    # def rand(self, seed: str | int | float | t.Sequence[t.Union[str, int, float]] = []) -> str:
    #     seed = [str(item) for item in App.Convert.To.enumeratable(seed)]
    #     seed.extend([str(id(self)), str(self.ts_('long'))])
    #     random.shuffle(seed)
    #     glue = str(random.choice(['!', '@', '$', '%', '^', '&', '*', '|', '-', '_', '+']))
    #     return App.Xxhash.xxh128_hexdigest(glue.join(seed))
    
    # def __repr__(self) -> str:
    #     return f'<<SENTINEL[{self.hash}]>>'
    
    # def __str__(self) -> str:
    #     return self.hash
### END: Sentinel

### BEGIN: Conf
@t.final
class _AppConf:
    __conf: dict[str, t.Any]
    
    def __init__(self, conf: t.Mapping[str, t.Any]):
        self.__conf = dict(conf)
    
    @staticmethod
    def path(path: str) -> str:
        return re.sub(r'\.+', '.', path).strip('.').strip()
    
    def all(self) -> dict[str, t.Any]:
        return self.__conf.copy()
    
    def get(self, path: str = '', default: t.Any = None) -> t.Any:
        path = self.path(path)
        if path == '':
            return self.all()
        else:
            return App.Data.get(self.all(), path, default)
    
    def has(self, path: str) -> bool:
        return App.Pydash.has(self.__conf, path)
    
    def blank(self, path: str) -> bool:
        return App.blank(self.get(path, App.Sentinel.UNSET))
    
    def filled(self, path: str) -> bool:
        return App.filled(self.get(path, App.Sentinel.UNSET))
    
    def pattern(self, path: str) -> re.Pattern:
        path = self.path(path)
        if not path.startswith('regex.'):
            path = f'regex.{path}'
        
        if self.blank(path):
            raise ValueError(f'Regex conf not found in [{path}]')
        
        cache_key = f'pattern.compiled.{path}'
        if not cache_key in App.cache:
            App.cache[cache_key] = re.compile(self.get(path))
        
        return App.cache[cache_key]
### END: Conf