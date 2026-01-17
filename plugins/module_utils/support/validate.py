### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, inspect, 
    App,
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Validate:
    @staticmethod
    def __blank(data: t.Any) -> bool:
        if data == None:
            return True
        elif data in [inspect._empty, inspect.Parameter.empty]:
            return True
        elif data == App.Sentinel.VOID:
            return True
        elif isinstance(data, str) and data.strip() == '':
            return True
        elif isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)) and len(data) == 0:
            return True
        elif isinstance(data, t.Mapping) and len(data.keys()) == 0:
            return True
        elif Validate.Ansible.blank(data):
            return True
        
        return False
    
    @staticmethod
    def blank(data: t.Any, key: t.Any = App.Sentinel.UNSET) -> bool:
        if key != App.Sentinel.UNSET:
            data = App.Data.get(data, key, App.Sentinel.UNSET)
        
        return Validate.__blank(data)
    
    @staticmethod
    def filled(data: t.Any, key: t.Any = App.Sentinel.UNSET) -> bool:
        if key != App.Sentinel.UNSET:
            data = App.Data.get(data, key, App.Sentinel.UNSET)
        
        return not Validate.__blank(data)
    
    class Ansible:
        @staticmethod
        def blank(data: t.Any) -> bool:
            if not isinstance(data, (str, object, type)):
                return False

            if isinstance(data, str):
                return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
            
            if not isinstance(data, type):
                data = type(data)
            
            for entry in App.Conf.get('ansible.blanks', []):
                if data.__module__ == entry[0] and data.__name__ == entry[1]:
                    return True

            return False