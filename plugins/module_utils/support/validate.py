### BEGIN: Imports
import typing as t
import inspect, base64, re
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils._app.conf import CONF
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch, ModeLookup
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, to_list, to_text, data_get, data_keys, data_values, dump, to_type_module, to_type_name, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Validate:
    @staticmethod
    def truthy(data: t.Any) -> bool:
        return to_text(data, strip_quotes=True).lower() in ('y', 'yes', 'on', 'true', '1', '1.0', 'enabled')
    
    @staticmethod
    def falsy(data: t.Any) -> bool:
        return to_text(data, strip_quotes=True).lower() in ('n', 'no', 'off', 'false', '0', '0.0', 'disabled')
    
    @staticmethod
    def item_exec(data: t.Any) -> bool:
        if not isinstance(data, t.Mapping):
            return True
        
        return not Validate.truthy(data_get(data, '_skip', None)) and not Validate.falsy(data_get(data, '_keep', None))
    
    @staticmethod
    def ansible_omitted(data: t.Any) -> bool:
        if isinstance(data, str):
            return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
        
        return Validate.type_module(data, 'ansible._internal._templating._utils') and Validate.type_name(data, '_OmitType')

    @staticmethod
    def ansible_blank(data: t.Any) -> bool:
        if not isinstance(data, (str, object, type)):
            return False

        if Validate.ansible_omitted(data):
            return True
        
        if not isinstance(data, type):
            data = type(data)
        
        for entry in CONF['ansible']['blanks']:
            if data.__module__ == entry[0] and data.__name__ == entry[1]:
                return True

        return False

    @staticmethod
    def ansible_trusted_template(*args, **kwargs) -> t.Any:
        from ansible.template import is_trusted_as_template
        return is_trusted_as_template(*args, **kwargs)
    
    @staticmethod
    def ansible_env()-> bool:
        import sys
        for mod in CONF['ansible']['entrypoints']:
            if mod in sys.modules:
                return True
        
        return False
    
    @staticmethod
    def blank_base(data: t.Any) -> bool:
        if data == None:
            return True
        elif data in [inspect._empty, inspect.Parameter.empty]:
            return True
        elif data == Sentinel.VOID:
            return True
        elif isinstance(data, str) and data.strip() == '':
            return True
        elif isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)) and len(data) == 0:
            return True
        elif isinstance(data, t.Mapping) and len(data.keys()) == 0:
            return True
        elif Validate.ansible_blank(data):
            return True
        
        return False

    @staticmethod
    def blank(data: t.Any, *of: str) -> bool:
        if len(of) > 0:
            match_ = ModeMatch.ALL
            
            for type_ in set(of):
                res = match_.early(type(data).__name__ != type_)
                
                if res != None:
                    return res
        
        return Validate.blank_base(data)
    
    @staticmethod
    def filled(data: t.Any, *of: str) -> bool:
        if len(of) > 0:
            match_ = ModeMatch.ALL
            
            for type_ in set(of):
                res = match_.early(type(data).__name__ != type_)
                
                if res != None:
                    return res
            
        return not Validate.blank_base(data)
    
    @staticmethod
    def broken_repr(data: t.Any) -> bool:
        try:
            repr(data)
            return False
        except Exception:
            return True
    
    @staticmethod
    def enumeratable(data: t.Any) -> bool:
        return isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray))
    
    @staticmethod
    def parsed(
        data: t.Any, 
        type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
    ) -> bool:
        is_mapping = isinstance(data, t.Mapping)
        is_enumeratable = Validate.enumeratable(data)
        
        if type_ == 'mapping':
            return is_mapping
        elif type_ == 'enumeratable':
            return is_enumeratable
        
        return is_mapping or is_enumeratable
    
    @staticmethod
    def json(
        data: t.Any, 
        type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
    ) -> bool:
        if not isinstance(data, str):
            return False
        
        from json import loads
        try:
            parsed = loads(data)
        except (Exception):
            return False
        
        return Validate.parsed(parsed, type_)

    @staticmethod
    def yaml(
        data: t.Any, 
        type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
    )-> bool:
        if not isinstance(data, str):
            return False
        
        from yaml import safe_load, safe_dump
        try:
            parsed = safe_load(data)
        except (Exception):
            return False
        
        return Validate.parsed(parsed, type_)

    @staticmethod
    def lua(
        data: t.Any, 
        type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
    ) -> bool:
        if not isinstance(data, str):
            return False
        
        from luadata import unserialize
        try:
            parsed = unserialize(data)
        except (Exception):
            return False
        
        return Validate.parsed(parsed, type_)

    @staticmethod
    def toml(
        data: t.Any, 
        type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
    ) -> bool:
        if not isinstance(data, str):
            return False
        
        from tomlkit import parse
        try:
            parsed = parse(data)
        except (Exception):
            return False
        
        return Validate.parsed(parsed, type_)
    
    @staticmethod
    def parsable(data: t.Any, type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any') -> bool:
        if Validate.json(data, type_):
            return True
        elif Validate.yaml(data, type_):
            return True
        elif Validate.toml(data, type_):
            return True
        elif Validate.yaml(data, type_):
            return True
        
        return False
    
    @staticmethod
    def base64(data: t.Any) -> bool:
        if not isinstance(data, str) or not data:
            return False

        try:
            bytes_ = data.encode('ascii')
            decoded = base64.b64decode(bytes_, validate=True)
            re_encoded = base64.b64encode(decoded)
            return re_encoded == bytes_
        except Exception:
            return False

    @staticmethod
    def type_module(data: t.Any, of: str) -> bool:
        return to_type_module(data) == of
    
    @staticmethod
    def type_name(data: t.Any, of: str) -> bool:
        return to_type_name(data) == of

    @staticmethod
    def ansible_hostvars(data: t.Any)-> bool:
        return isinstance(data, object) and Validate.type_module(data, 'ansible.vars.hostvars') and Validate.type_name(data, 'HostVars')

    @staticmethod
    def ansible_hostvarsvars(data: t.Any)-> bool:
        return isinstance(data, object) and Validate.type_module(data, 'ansible.vars.hostvars') and Validate.type_name(data, 'HostVarsVars')
    
    @staticmethod
    def type_of(
        data: t.Any,
        of: t.Any,
    ) -> bool:
        if isinstance(of, type):
            return isinstance(data, of)
        elif isinstance(of, t.Callable):
            return of(data) == True
        elif isinstance(of, str):
            return Validate.type_name(data, of)
        
        raise ValueError(f'Invalid type [{to_type_name(of)}] for `of` for type_of validation.')
    
    @staticmethod
    def type_of_match(
        data: t.Any,
        of: t.Sequence[t.Any],
        match: t.Union[str, ModeMatch] = ModeMatch.ANY,
    ) -> bool:
        of = pydash.uniq(pydash.flatten_deep(to_list(of)))
        match = ModeMatch.make(match)
        
        for check in of:
            res = match.early(Validate.type_of(data, check))
            
            if res != None:
                return res
        
        return match.final()
        
    @staticmethod
    def mapping_of(data: t.Any, of: t.Any, match: t.Union[str, ModeMatch] = ModeMatch.ANY) -> bool:
        if not isinstance(data, t.Mapping):
            return False
        
        return Validate.iterable_of(data, of, match)
    
    @staticmethod
    def iterable_of(data: t.Iterable, of: t.Any, match: t.Union[str, ModeMatch] = ModeMatch.ANY) -> bool:
        if not isinstance(data, t.Iterable) or isinstance(data, (str, bytes, bytearray)):
            return False
        
        data = data.values() if isinstance(data, t.Mapping) else data
        master = ModeMatch.ALL
        for item in data:
            res = master.early(Validate.type_of_match(item, of, match))

            if res != None:
                return res
        
        return master.final()

    @staticmethod
    def enumeratable_of(data: t.Any, of: t.Any, match: t.Union[str, ModeMatch] = ModeMatch.ANY) -> bool:
        if Validate.enumeratable(data):
            return False
        
        return Validate.iterable_of(data, of, match)

    @staticmethod
    def task_cmd_changed(data: t.Mapping) -> bool:
        return Validate.filled(data.get('start', None)) and Validate.filled(data.get('end', None))
    
    @staticmethod
    def task_cmd_failed(data: t.Mapping, /, basic: bool = False) -> bool:
        if basic:
            return data.get('failed', None) == True
        
        return Validate.task_cmd_changed(data) and isinstance(data.get('rc', None), int) and data.get('rc', None) > 0
    
    @staticmethod
    def contains(
        data: t.Iterable,
        *search, 
        match: t.Union[ModeMatch, str],
        lookup: t.Union[ModeLookup, str],
    ) -> bool:
        if Validate.blank(search):
            raise ValueError('No search item provided for contains validation.')

        if Validate.blank(data):
            return False
        
        match = ModeMatch.make(match)
        lookup = ModeLookup.make(lookup)
        search_in: list = []
        
        if lookup == ModeLookup.KEY or lookup == ModeLookup.ANY:
            search_in.extend(data_keys(data))
        
        if lookup == ModeLookup.VALUE or lookup == ModeLookup.ANY:
            search_in.extend(data_values(data))
        
        for item in search:
            res = match.early(item in search_in)

            if res != None:
                return res

        return match.final()
    
    @staticmethod
    def str_int(data: str) -> bool:
        return re.match(r"^[-]?[0-9]+$", data) != None