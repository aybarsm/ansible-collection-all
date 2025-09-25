import pydash as dot

class Data:
    @staticmethod
    def to_dot(data, prepend='') -> dict:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        ret = {}
    
        if Validate.is_sequence(data):
            for key, value in enumerate(data):
                new_key = f"{prepend}{str(key)}"
                if value and (Validate.is_mapping(value) or Validate.is_sequence(value)):
                    ret.update(Data.to_dot(value, new_key + '.'))
                else:
                    ret[new_key] = value
        elif Validate.is_mapping(data):
            for key, value in data.items():
                new_key = f"{prepend}{key}"
                if value and (Validate.is_mapping(value) or Validate.is_sequence(value)):
                    ret.update(Data.to_dot(value, new_key + '.'))
                else:
                    ret[new_key] = value
        
        return ret
    
    @staticmethod
    def dot():
        return dot
    
    @staticmethod
    def get(data, key, default = None):
        return dot.get(data, key, default)
    
    @staticmethod
    def set(data, key, value):
        return dot.set_(data, key, value)
    
    @staticmethod
    def has(data, key):
        return dot.has(data, key)

    @staticmethod
    def forget(data, key):
        return dot.unset(data, key)

    @staticmethod
    def iterate(data, callback, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        Validate.require(['dict', 'iterable_of_dicts'], data, 'data')
        Validate.require(['callable'], callback, 'callback')
        if Validate.blank(data):
            return data
        
        mode = Data.get(kwargs, 'mode', 'filter')
        if mode not in ['filter', 'map']:
            raise ValueError("Data._iterate: Accepted modes are filter, map")
        
        is_map = mode == 'map'
        is_negate = Data.get(kwargs, 'negate', False)
        if is_map and is_negate:
            raise ValueError("Data._iterate: Negate available only for filter mode")
        
        is_dict = Validate.is_dict(data)
        is_keys = Data.get(kwargs, 'keys', False)
        if not is_dict and is_keys:
            raise ValueError("Data._iterate: Keys available only for dicts")
        
        if is_dict and not is_keys:
            return Helper.callback(callback, data)

        ret = {} if is_dict else (data if is_map else [])

        if is_dict:
            for key, value in data.items():
                res = Helper.callback(callback, value, key)
                if is_map:
                    ret[key] = res
                else:
                    res = not res if is_negate else res
                    if res:
                        ret[key] = value
        else:
            for idx in (range(0, len(data))):
                res = Helper.callback(callback, data[idx], idx)
                if is_map:
                    ret[idx] = res
                else:
                    res = not res if is_negate else res
                    if res:
                        ret.append(data[idx]) #type: ignore
        
        return ret
    
    @staticmethod
    def pluck(data, key):
        return dot.pluck(data, key)
        
    # @staticmethod
    # def only_with(data, *args, **kwargs):
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
    #     meta = Data.get(kwargs, 'meta', False)
    #     if Validate.blank(data) or (Validate.blank(args) and not meta):
    #         return data
        
    #     meta_fix = Data.get(kwargs, 'meta_fix', False)        
    #     ret = Data.iterate(
    #         data, 
    #         lambda value, key = None: dot.pick_by(value, lambda value, key: (Validate.filled(args) and key in args) or (meta and str(key).startswith('_'))),
    #         mode = 'map' if Validate.is_iterable(data) else 'filter',
    #     )
    #     if meta and meta_fix:
    #         ret = Data.iterate(
    #             data, 
    #             lambda value, key = None: dot.map_keys(value, lambda value, key: str(key).lstrip('_')),
    #             mode = 'map' if Validate.is_iterable(data) else 'filter',
    #         )
        
    #     return ret

    # @staticmethod
    # def only_with(data, *args, **kwargs):
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
    #     Validate.require(['dict', 'iterable_of_dicts'], data, 'data')
    #     Validate.require(['iterable_of_strings'], args, 'args')

    #     meta = Data.get(kwargs, 'meta', False)
    #     meta_fix = Data.get(kwargs, 'meta_fix', False)
    #     if Validate.blank(args) and not meta:
    #         return data
        
    #     ret = []
    #     is_dict = Validate.is_dict(data)

    #     for item in Filter.to_iterable(data):
    #         new_item = {}
    #         for key in item.keys():
    #             is_meta = meta and str(key).startswith('_')
    #             if key not in args and not is_meta:
    #                 continue
                
    #             new_key = str(key).lstrip('_') if is_meta and meta_fix else key
                
    #             Data.set(new_item, new_key, Data.get(item, key))
            
    #         ret.append(new_item)
        
    #     return ret[0] if is_dict else ret

    @staticmethod
    def only_with(data, *args, **kwargs) -> dict | list:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        Validate.require(['dict', 'iterable_of_dicts'], data, 'data')
        Validate.require(['iterable_of_strings'], args, 'args')

        meta = Data.get(kwargs, 'meta', False)
        meta_fix = Data.get(kwargs, 'meta_fix', False)
        no_dot = Data.get(kwargs, 'no_dot', False)
        if Validate.blank(args) and not meta:
            return data
        
        ret = []
        is_dict = Validate.is_dict(data)
        args = list(args)

        for item in Filter.to_iterable(data):
            keys = args.copy()
            meta_keys = [meta_key for meta_key in item.keys() if str(meta_key).startswith('_')] if meta else []
            if Validate.filled(meta_keys):
                keys.extend(meta_keys)
            
            new_item = {}
            for key in keys:
                key_exists = (no_dot and key in item) or (not no_dot and Data.has(item, key))
                if not key_exists:
                    continue

                is_meta = meta and str(key).startswith('_')
                new_key = str(key).lstrip('_') if is_meta and meta_fix else key
                
                if no_dot:
                    new_item[new_key] = item[key]
                else:
                    Data.set(new_item, new_key, Data.get(item, key))
            
            ret.append(new_item)
        
        return ret[0] if is_dict else ret
    
    # @staticmethod
    # def all_except(data, *args, **kwargs):
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
    #     omitted = Data.get(kwargs, 'omitted', False)
    #     meta = Data.get(kwargs, 'meta', False)
    #     blank = Data.get(kwargs, 'blank', False)

    #     return Data.iterate(
    #         data, 
    #         lambda value, key = None: dot.omit_by(value, lambda value, key: 
    #                                               (Validate.filled(args) and key in args) 
    #                                               or (omitted and Validate.is_omitted(key)) 
    #                                               or (meta and str(key).startswith('_')))
    #                                               or (blank and Validate.blank(value))
    #                                               )
    @staticmethod
    def all_except(data, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        Validate.require(['dict', 'iterable_of_dicts'], data, 'data')
        Validate.require(['iterable_of_strings'], args, 'args')

        meta = Data.get(kwargs, 'meta', False)
        omitted = Data.get(kwargs, 'omitted', False)
        blank = Data.get(kwargs, 'blank', False)
        no_dot = Data.get(kwargs, 'no_dot', False)
        if Validate.blank(args) and not meta and not omitted and not blank:
            return data

        is_dict = Validate.is_dict(data)
        args = list(args)
        ret = []

        for item in Filter.to_iterable(data):
            keys = args.copy()
            
            exclude_keys = [exc_key for exc_key in item.keys() if str(exc_key).startswith('_')] if meta else []
            if Validate.filled(exclude_keys):
                keys.extend(exclude_keys)
            
            exclude_value_keys = [exc_key for exc_key, exc_value in item.items() if (omitted and Validate.is_omitted(exc_value)) or (blank and Validate.blank(exc_value))] if omitted or blank else []
            if Validate.filled(exclude_value_keys):
                keys.extend(exclude_value_keys)

            new_item = item.copy()
            
            for key in keys:
                key_exists = (no_dot and key in item) or (not no_dot and Data.has(item, key))
                if not key_exists:
                    continue
                
                if no_dot:
                    del new_item[key]
                else:
                    Data.forget(new_item, key)
            
            ret.append(new_item)
        
        return ret[0] if is_dict else ret

    @staticmethod
    def merge_dicts(d1, d2, **kwargs):
        recursive = kwargs.get('recursive', False)
        list_merge = kwargs.get('list_merge', 'replace')

        result = dict(d1)
        for k, v in d2.items():
            if (
                recursive
                and k in result
                and isinstance(result[k], dict)
                and isinstance(v, dict)
            ):
                result[k] = Data.merge_dicts(result[k], v, **kwargs)

            elif isinstance(result.get(k), list) and isinstance(v, list):
                if list_merge == "replace":
                    result[k] = v
                elif list_merge == "append":
                    result[k] = result[k] + v
                elif list_merge == "append_rp":
                    result[k] = result[k] + [x for x in v if x not in result[k]]
                elif list_merge == "prepend":
                    result[k] = v + result[k]
                elif list_merge == "prepend_rp":
                    result[k] = v + [x for x in result[k] if x not in v]
                elif list_merge == "keep":
                    pass
                else:
                    raise ValueError(f"Unknown list_merge mode: {list_merge}")
            else:
                result[k] = v
        return result
    
    @staticmethod
    def combine(*args, **kwargs):
        if not args:
            return {}
        
        result = args[0]

        for d in args[1:]:
            result = Data.merge_dicts(result, d, **kwargs)

        return result

    @staticmethod
    def query(data, query, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data_query import DataQuery
        dq = DataQuery(query, data, *args, **kwargs)

        return dq.results()