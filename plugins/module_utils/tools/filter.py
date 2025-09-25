from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
class Filter:
    @staticmethod
    def to_ansible_type(data):
        match data:
            case 'str' | 'string':
                return 'str'
            case 'int' | 'integer':
                return 'integer'
            case 'bool' | 'boolean':
                return 'bool'
            case 'float' | 'double' | 'number':
                return 'float'
            case 'list' | 'array' | 'arr':
                return 'list'
            case 'dict' | 'object':
                return 'dict'
            case 'path' | 'file':
                return 'path'
            case _:
                raise ValueError(f"Undefined to_ansible_type: {data}")
    
    @staticmethod
    def to_iterable(data):
        return list(data) if Validate.is_sequence(data) else [data]
    
    @staticmethod
    def to_querystring(data, keyAttr, valAttr=None, assignChar='=', joinChar='&', recurse=None, recurseIndentSteps=0, recurseIndentChar=' ', repeatJoinCharOnMainLevels=False):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        if Validate.is_dict(data):
            data = [data]

        result = []

        def _to_querystring(innerData, level = 0):
            indent = recurseIndentChar * (level * recurseIndentSteps)
            for item in innerData:
                if keyAttr in item:
                    if repeatJoinCharOnMainLevels and level == 0:
                        result.append('')
                    if valAttr and valAttr in item:
                        result.append(f"{indent}{item[keyAttr]}{assignChar}{item[valAttr]}")
                    else:
                        result.append(f"{indent}{item[keyAttr]}")

                    if recurse and recurse in item and item[recurse]:
                        _to_querystring(item[recurse], level + 1)

        _to_querystring(data)

        return joinChar.join(result).strip(joinChar)

    @staticmethod
    def combine_match(data, items, attribute, *args, **kwargs):
        import re
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        Validate.require('string', data, 'data')
        Validate.require('string', attribute, 'attribute')
        Validate.require(['dict', 'iterable_of_dicts'], items, 'items')        

        is_prepare = Data.get(kwargs, 'reverse_args', False)
        filter_args = Data.only_with(kwargs, 'recursive', 'list_merge')
        ret = []

        for item in Filter.to_iterable(items):
            pattern = Data.get(item, attribute)
            if not Validate.is_string(pattern) or Validate.blank(pattern):
                continue
                
            if is_prepare:
                pattern = Str.wrap(pattern, '^', '$')
                
            if re.match(rf"{pattern}", data):
                ret.append(item)
        
        if Validate.filled(args):
            ret.extend(list(args))
        
        ret = [Filter.to_safe_json(item) if Validate.is_ansible_mapping(item) else item for item in ret]

        return Filter.ansible('ansible.builtin.combine', *ret, **dict(filter_args))
    
    # @staticmethod
    # def combine_match(data, patterns, *args, **kwargs):
    #     import re
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
    #     Validate.require('string', data, 'data')
    #     Validate.require(['iterable_of_strings', 'dict', 'iterable_of_dicts'], patterns, 'patterns')
        
    #     if Validate.is_dict(patterns) or Validate.is_iterable_of_dicts(patterns):
    #         if not Data.has(kwargs, 'attribute'):
    #             raise ValueError(f"Kwargs must contain attribute when patterns are dict or iterable of dicts")
    #         elif Validate.is_dict(patterns) and Validate.blank(args):
    #             raise ValueError(f"Args cannot be blank when patterns is a dict")
    #     elif Validate.blank(args):
    #         raise ValueError(f"Args cannot be blank when patterns is an iterable")
                
            
    #     filter_args = Data.only_with(kwargs, 'recursive', 'list_merge')

    #     is_prepare = Data.get(kwargs, 'reverse_args', False)
    #     is_reverse_args = Data.get(kwargs, 'reverse_args', False)
    #     is_reverse_ = Data.get(kwargs, 'reverse_args', False)
            
            
        
        
    #     kwargs = dict(Data.all_except(dict(kwargs), 'prepare'))

    #     ret = {}
    #     for item in patterns:
    #         pattern = item.get(attribute)
    #         if not pattern:
    #             continue
                
    #         if is_prepare:
    #             pattern = Str.wrap(pattern, '^', '$')
                
    #         if re.match(rf"{pattern}", data):
    #             ret = Filter.ansible('ansible.builtin.combine', ret, item, **kwargs)
            
    #     return ret
    
    @staticmethod
    def combine_reverse(data, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        args = list(args)
        args.reverse()
        args.append(data)
        args = [Filter.to_safe_json(item) if Validate.is_ansible_mapping(item) else item for item in args]

        return Filter.ansible('ansible.builtin.combine', *args, **kwargs)
    
    @staticmethod
    def ansible(filter_name, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.jinja import Jinja
        jinja = Jinja()
        return jinja.filter(filter_name, *args, **kwargs)
    
    @staticmethod
    def hostvars_to_dict(obj):
        result = {}
        for host in obj:
            try:
                raw_vars = obj.raw_get(host)
                result[host] = Filter.to_safe_json(raw_vars)
            except Exception as e:
                result[host] = f"<error extracting hostvars for {host}: {e}>"
        return result
    
    @staticmethod
    def hostvarsvars_to_dict(obj):
        try:
            return Filter.to_safe_json(obj._vars)
        except Exception as e:
            return f"<error extracting HostVarsVars: {e}>"
    
    @staticmethod
    def lazytemplatedict_to_dict(obj):
        try:
            return Filter.to_safe_json(dict(obj.items()))
        except Exception as e:
            return f"<error extracting HostVarsVars: {e}>"
    
    @staticmethod
    def to_safe_json(data):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        if isinstance(data, (str, int, float, bool)) or data is None:
            return data

        elif Validate.is_hostvars(data):
            return Filter.hostvars_to_dict(data)
        elif Validate.is_hostvarsvars(data):
            return Filter.hostvarsvars_to_dict(data)
        elif Validate.is_lazytemplatedict(data):
            return Filter.lazytemplatedict_to_dict(data)
        elif isinstance(data, dict):
            return {str(k): Filter.to_safe_json(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [Filter.to_safe_json(item) for item in data]
        elif hasattr(data, '__str__'):
            try:
                return str(data)
            except Exception:
                return "<unserializable object>"

        # Fallback
        return f"<unsupported type: {type(data)}>"
    
    @staticmethod
    def top_level_dirs(paths, *args, **kwargs):
        import os
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        if Validate.blank(paths):
            return []

        ret = []

        norm_paths = sorted(set(os.path.normpath(p) for p in paths), key=lambda p: p.count(os.sep), reverse=True)
        for path in norm_paths:
            if not any(os.path.commonpath([path, existing]) == path for existing in ret):
                ret.append(path)

        return ret
    
    @staticmethod
    def to_list_dicts(data, defaults={}, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data

        no_dot = kwargs.get('no_dot', False)
        ret = []

        for keyIndex in range(0, len(data[list(data.keys())[0]])):
            new_item = defaults.copy()

            for dataKey in data.keys():
                if no_dot:
                    new_item[dataKey] = data[dataKey][keyIndex]
                else:
                    Data.set(new_item, dataKey, data[dataKey][keyIndex])

            ret.append(new_item)

        return ret
    
    @staticmethod
    def dirname(path):
        import os
        return os.path.dirname(path)

    @staticmethod
    def basename(path):
        import os
        return os.path.basename(path)

    @staticmethod
    def ansible_combine(*args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        from ansible.plugins.filter.core import combine

        is_reverse = kwargs.get('reverse', False)

        args = list(args)
        if is_reverse:
            args.reverse()
        
        args = [Filter.to_safe_json(item) if Validate.is_ansible_mapping(item) else item for item in args]
        kwargs = Data.all_except(dict(kwargs), 'reverse')

        return combine(*args, **kwargs)

    # @staticmethod
    # def flatten(data, levels=None, skip_nulls=True):
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
    #     ret = []
    #     for element in data:
    #         if skip_nulls and element in (None, 'None', 'null'):
    #             # ignore null items
    #             continue
    #         elif Validate.is_sequence(element):
    #             if levels is None:
    #                 ret.extend(Filter.flatten(element, skip_nulls=skip_nulls))
    #             elif levels >= 1:
    #                 # decrement as we go down the stack
    #                 ret.extend(Filter.flatten(element, levels=(int(levels) - 1), skip_nulls=skip_nulls))
    #             else:
    #                 ret.append(element)
    #         else:
    #             ret.append(element)

    #     return ret
    
    @staticmethod
    def to_native(*args, **kwargs):
        from ansible.module_utils.common.text.converters import to_native
        return to_native(*args, **kwargs)