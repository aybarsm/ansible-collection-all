def _str_find(haystack, needle, reverse = False, before = True):
    index = haystack.rfind(needle) if reverse else haystack.find(needle)
    return haystack if index == -1 else (haystack[:index] if before else haystack[index + len(needle):])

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
            result[k] = merge_dicts(result[k], v, **kwargs)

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

def combine(*args, **kwargs):
    if not args:
        return {}
    
    result = args[0]

    for d in args[1:]:
        result = merge_dicts(result, d, **kwargs)

    return result

def str_before(haystack, needle):
    return _str_find(haystack, needle)

def str_before_last(haystack, needle):
    return _str_find(haystack, needle, reverse = True)

def str_after(haystack, needle):
    return _str_find(haystack, needle, reverse = False, before = False)

def str_after_last(haystack, needle):
    return _str_find(haystack, needle, reverse = True, before = False)

def str_case_snake(data):
    import re
    s = re.sub(r'([A-Z][a-z]+)', r' \1',
                   re.sub(r'([A-Z]+)', r' \1',
                          data.replace('-', ' ')))
    return '_'.join(s.split()).lower()

def to_md5(data):
    import hashlib
    return hashlib.md5(str(data).encode()).hexdigest()

def to_ansible_type(data):
    match data:
        case 'str' | 'string':
            return 'str'
        case 'int' | 'integer':
            return 'integer'
        case 'bool' | 'boolean':
            return 'boolean'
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