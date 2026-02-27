### BEGIN: Imports
import typing as t
import inspect, pydash
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils._app.conf import CONF
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

def _convert():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
    return Convert

class Validate:
    @staticmethod
    def truthy(data: t.Any) -> bool:        
        return _convert().to_text(data).lower() in ('y', 'yes', 'on', 'true', '1', '1.0', 'enabled')
    
    @staticmethod
    def falsy(data: t.Any) -> bool:
        return _convert().to_text(data).lower() in ('n', 'no', 'off', 'false', '0', '0.0', 'disabled')
    
    @staticmethod
    def ansible_blank(data: t.Any) -> bool:
        if not isinstance(data, (str, object, type)):
            return False

        if isinstance(data, str):
            return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
        
        if not isinstance(data, type):
            data = type(data)
        
        for entry in CONF['ansible']['blanks']:
            if data.__module__ == entry[0] and data.__name__ == entry[1]:
                return True

        return False
    
    @staticmethod
    def blank(data: t.Any) -> bool:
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
    def filled(data: t.Any) -> bool:
        return not Validate.blank(data)