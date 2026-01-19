### BEGIN: Imports
import typing as t
import types as tt
import annotated_types as at
import enum, uuid
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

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