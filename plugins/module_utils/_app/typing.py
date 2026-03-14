### BEGIN: Imports
import typing as t
import enum
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

T = t.TypeVar("T")
AnyT = t.TypeVar("AnyT", bound=type[t.Any])
EnumT = t.TypeVar("EnumT", bound="enum.Enum")
FlagT = t.TypeVar("FlagT", bound="enum.Flag")