from pydash import is_dict


class Validate:
    @staticmethod
    def is_string(data):
        return isinstance(data, str)

    @staticmethod
    def is_list(data):
        return isinstance(data, list)
    
    @staticmethod
    def is_tuple(data):
        return isinstance(data, tuple)
    
    @staticmethod
    def is_iterable(data):
        return Validate.is_list(data) or Validate.is_tuple(data)
    
    @staticmethod
    def is_dict(data):
        return isinstance(data, dict)
    
    @staticmethod
    def is_bool(data):
        return isinstance(data, bool)
    
    @staticmethod
    def is_omitted(data):
        return Validate.is_string(data) and data.startswith('__omit_place_holder__')
    
    @staticmethod
    def is_defined(data):
        return not Validate.is_undefined(data)
    
    @staticmethod
    def is_undefined(data):
        return isinstance(data, object) and str(data).startswith('AnsibleUndefined')

    @staticmethod
    def is_blank(data):
        if Validate.is_string(data) and data.strip() == '':
            return True
        elif Validate.is_iterable(data) and len(data) == 0:
            return True
        elif Validate.is_dict(data) and len(data.keys()) == 0:
            return True
        elif data is None:
            return True
        elif Validate.is_undefined(data):
            return True
        elif Validate.is_omitted(data):
            return True
        
        return False
    @staticmethod
    def is_filled(data):
        return not Validate.is_blank(data)
    
    @staticmethod
    def blank(data):
        return Validate.is_blank(data)
    
    @staticmethod
    def filled(data):
        return Validate.is_filled(data)
    
    @staticmethod
    def contains(data, *args, **kwargs):
        is_all = kwargs.get('all', False)
        args = list(args)        
        
        return all([item in data for item in args]) if is_all else any([item in data for item in args])

class Filter:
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
                result[k] = Filter.merge_dicts(result[k], v, **kwargs)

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
        # from ..common.jinja import Jinja
        # jinja_object = Jinja()
        # return jinja_object.filter('combine', *args, **kwargs)
        # from ansible.plugins.filter.core import combine as ansible_combine
        # return ansible_combine(*args, **kwargs)
        if not args:
            return {}
        
        result = args[0]

        for d in args[1:]:
            result = Filter.merge_dicts(result, d, **kwargs)

        return result

    @staticmethod
    def str_find(haystack, needle, reverse = False, before = True):
        index = haystack.rfind(needle) if reverse else haystack.find(needle)
        return haystack if index == -1 else (haystack[:index] if before else haystack[index + len(needle):])
    
    @staticmethod
    def str_before(haystack, needle):
        return Filter.str_find(haystack, needle)
    
    @staticmethod
    def str_before_last(haystack, needle):
        return Filter.str_find(haystack, needle, reverse = True)
    
    @staticmethod
    def str_after(haystack, needle):
        return Filter.str_find(haystack, needle, reverse = False, before = False)
    
    @staticmethod
    def str_after_last(haystack, needle):
        return Filter.str_find(haystack, needle, reverse = True, before = False)
    
    @staticmethod
    def str_case_snake(data):
        import re
        s = re.sub(r'([A-Z][a-z]+)', r' \1',
                    re.sub(r'([A-Z]+)', r' \1',
                            data.replace('-', ' ')))
        return '_'.join(s.split()).lower()
    
    @staticmethod
    def to_md5(data):
        import hashlib
        return hashlib.md5(str(data).encode()).hexdigest()
    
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
        return data if Validate.is_list(data) else (list(data) if Validate.is_tuple(data) else [data])
    
    @staticmethod
    def dict_only_with(data, keys = []):
        data_keys = data.keys()
        for key in data_keys:
            if key not in keys:
                del data[key]
        
        return data
    
    @staticmethod
    def dict_all_except(data, keys = []):
        data_keys = data.keys()
        for key in data_keys:
            if key in keys:
                del data[key]
        
        return data
    
    @staticmethod
    def dict_wo_blank(data):
        data_keys = data.keys()

        for key in data_keys:
            if Validate.blank(data[key]):
                del data[key]
        
        return data
    
    @staticmethod
    def list_wo_blank(data):
        if Validate.blank(data):
            return data
        
        data = Filter.to_iterable(data)

        for i in range(0, (len(data) - 1)):
            if Validate.blank(data[i]):
                del data[i]
        
        return data
    
    @staticmethod
    def url_strip(data):
        import re
        return re.sub(r'^https?://', '', data)
    
    @staticmethod
    def urlencode(data, **kwargs):
        from urllib.parse import urlencode
        keys = data.keys()
        for key in keys:
            if Validate.is_bool(data[key]):
                data[key] = 'true' if data[key] else 'false'
        
        return urlencode(data, **kwargs)
    
    @staticmethod
    def to_querystring(data, keyAttr, valAttr=None, assignChar='=', joinChar='&', recurse=None, recurseIndentSteps=0, recurseIndentChar=' ', repeatJoinCharOnMainLevels=False):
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