### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   t, tt, 
   EnumT, FlagT, 
   App, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class BaseEnum(t.Generic[EnumT]):
    def __is_or_not(self, is_: bool, *of: EnumT | int | str) -> bool:
        for _ in of:
            made = self.make(_) #type: ignore[assignment]
            if is_ and self == made:
                return True
            elif not is_ and self == made:
                return False
        
        return True if not is_ else False

    def is_(self, *of: EnumT | int | str) -> bool:
        return self.__is_or_not(True, *of)
    
    def not_(self, *of: EnumT | int | str) -> bool:
        return self.__is_or_not(False, *of)
    
    @classmethod
    def names(cls: type[EnumT]) -> tuple[str, ...]: #type: ignore[assignment]
        return tuple(cls.__members__.keys())
    
    @classmethod
    def values(cls: type[EnumT]) -> tuple[t.Any, ...]: #type: ignore[assignment]
        return tuple(cls.__members__.values())
    
    @classmethod
    def items(cls: type[EnumT]) -> tt.MappingProxyType[t.Any, tuple[str, ...]]: #type: ignore[assignment]
        ret: dict[t.Any, set[str]] = {}

        for name, member in cls.__members__.items():
            if member.value not in ret:
                ret[member.value] = set([str(member.value).upper(), str(member.value).lower()])
            
            ret[member.value].add(str(name).upper())
            ret[member.value].add(str(name).lower())
        
        return tt.MappingProxyType({key_: tuple(val_) for key_, val_ in ret.items()})
    
    @classmethod
    def make(cls: type[EnumT], data: t.Any) -> EnumT: #type: ignore[assignment]
        if isinstance(data, cls):
            return data
        
        for name, member in cls.__members__.items():
            if data in [name, member, member.value]:
                return member
            elif isinstance(data, str):
                if data.upper() == name.upper():
                    return member
                elif isinstance(member.value, str) and data.upper() == member.value.upper():
                    return member
        
        raise ValueError(f"No member in {cls.__name__} with value {data!r}")
    
    @classmethod
    def try_from(cls: type[EnumT], value: t.Any) -> t.Optional[EnumT]: #type: ignore[assignment]
        if isinstance(value, cls):
            return value
    
        try:
            return cls.make(value) #type: ignore[assignment]
        except ValueError:
            return None

class BaseFlag(t.Generic[FlagT]):
    def has(self, *of: FlagT | int | str, is_all: bool = False) -> bool:
        for item in of:
            item = self.make(item) #type: ignore[assignment]
            if not is_all and item in self:
                return True
            elif is_all and not item in self:
                return False
        
        return True if is_all else False
    
    @classmethod
    def names(cls: type[FlagT]) -> tuple[str, ...]: #type: ignore[assignment]
        return tuple(cls.__members__.keys())
    
    @classmethod
    def values(cls: type[FlagT]) -> tuple[t.Any, ...]: #type: ignore[assignment]
        return tuple(cls.__members__.values())
    
    @classmethod
    def items(cls: type[FlagT]) -> tt.MappingProxyType[int, tuple[str, ...]]: #type: ignore[assignment]
        ret: dict[int, set[str]] = {}

        for name, member in cls.__members__.items():
            if member.value not in ret:
                ret[member.value] = set([str(member.value).upper(), str(member.value).lower()])
            
            ret[member.value].add(str(name).upper())
            ret[member.value].add(str(name).lower())
        
        return tt.MappingProxyType({key_: tuple(val_) for key_, val_ in ret.items()})
    
    @classmethod
    def make(cls: type[FlagT], *data: FlagT | int | str) -> FlagT: #type: ignore[assignment]
        flags = set()

        for item in data:
            resolved = cls.try_from(item) #type: ignore[assignment]

            if resolved == None:
                raise ValueError(f"No member in {cls.__name__} with value {item!r}")
            
            flags.add(resolved.value)
            
        return cls(sum(flags))
    
    @classmethod
    def try_from(cls: type[FlagT], value: FlagT | int | str) -> t.Optional[FlagT]: #type: ignore[assignment]
        if isinstance(value, cls):
            return value
        
        items = cls.items() #type: ignore[assignment]
        if value in items:
            return cls(value)
        
        if isinstance(value, str):
            value = value.upper()

        for val_, names in items.items():
            if value in names:
                return cls(val_)
        
        return None