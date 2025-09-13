from __future__ import annotations
from ansible.errors import AnsiblePluginError, AnsibleFilterError
import hashlib, base64, json, string, random, math, re, inspect, os, copy as copyBase
from datetime import datetime, timezone
from ansible_collections.aybarsm.all.plugins.common import validate, jinja, data as dot


def copyDeep(item):
    return copyBase.deepcopy(item)

def resolvePath(*args):
    ret = []

    for arg in args:
        ret.append(str(arg).strip().strip('/'))
    
    return '/' + '/'.join(ret)

def collect(data):
    from ansible_collections.aybarsm.all.plugins.common import collection
    return collection.Collection(data)

def fluent(data):
    from ansible_collections.aybarsm.all.plugins.common import fluent
    return fluent.Fluent(data)

def toString(data, trim=False):
    result = ''
    if isinstance(data, str):
        result = data
    elif isinstance(data, dict) or isinstance(data, list) or isinstance(data, tuple):
        result = toJson(data)
    else:
        result = str(data)

    return result.strip() if trim else result

def toMd5(data):
    return hashlib.md5(str(data).encode()).hexdigest()

def toBase64Encode(data):
    return base64.b64encode(data.encode()).decode()

def toB64Encode(data):
    return toBase64Encode(data)

def toBase64Decode(data):
    return base64.b64decode(data).decode()

def toB64Decode(data):
    return toBase64Decode(data)

def toJson(data):
    return json.dumps(data)

def toMd5Base64Encode(data, to_string=False, trim=False):
    if to_string:
        data = to_string(data, trim)

    return toBase64Encode(toMd5(data))

def toIterable(data):
    return data if validate.isList(data) else (list(data) if validate.isTuple(data) else [data])

def tsIso8601(nanoSeconds = False):
    now = datetime.now(timezone.utc)
    datetime_str = now.strftime("%Y-%m-%dT%H:%M:%S")
    if nanoSeconds:
        datetime_str += f".{now.microsecond * 1000:09d}Z"
    else:
        datetime_str += 'Z'
    
    return datetime_str

def tsRand(randLen = 16):
    return '|'.join([
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.ceil(randLen/2))),
        tsIso8601(True),
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.floor(randLen/2)))
    ])

def toComparableStr(data):
    if validate.isDict(data):
        from ansible_collections.aybarsm.all.plugins.common import data as dot
        return toJson(dot.order(data))
    elif validate.isList(data):
        return toJson(data)
    elif validate.isTuple(data):
        return toJson(list(data))
    elif validate.isInt(data) or validate.isFloat(data):
        return str(data)
    elif validate.isBool(data):
        return 'true' if data == True else 'false'
    else:
        return data

def _strFind(haystack, needle, reverse = False, before = True):
    index = haystack.rfind(needle) if reverse else haystack.find(needle)
    return haystack if index == -1 else (haystack[:index] if before else haystack[index + len(needle):])

def strBefore(haystack, needle):
    return _strFind(haystack, needle)

def strBeforeLast(haystack, needle):
    return _strFind(haystack, needle, reverse = True)

def strAfter(haystack, needle):
    return _strFind(haystack, needle, reverse = False, before = False)

def strAfterLast(haystack, needle):
    return _strFind(haystack, needle, reverse = True, before = False)

def strReplace(search, replace, haystack):
    return haystack.replace(search, replace)

def placeholder(randLen = 32):
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond * 1000:09d}Z"

    return '|'.join([
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.ceil(randLen/2))),
        now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond * 1000:09d}Z",
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.floor(randLen/2)))
    ])



def strBetween(haystack, start_needle, end_needle, limit=1):
    if not all(isinstance(s, str) for s in [haystack, start_needle, end_needle]):
        raise AnsibleFilterError("All haystack, start_needle, and end_needle must be strings for 'between' filter.")
    
    try:
        limit = int(limit)
    except (ValueError, TypeError):
        raise AnsibleFilterError("The 'limit' parameter for the 'between' filter must be an integer.")

    found_substrings = []
    current_pos = 0
    while True:
        # Find the start needle
        start_index = haystack.find(start_needle, current_pos)
        if start_index == -1:
            break

        # Find the end needle after the start needle
        search_from = start_index + len(start_needle)
        end_index = haystack.find(end_needle, search_from)
        if end_index == -1:
            break
        
        # Extract the substring and add it to our list
        found_substrings.append(haystack[search_from:end_index])
        
        # Move the current position to after the found substring to find the next one
        current_pos = end_index + len(end_needle)

    if limit == 1:
        return found_substrings[0] if found_substrings else ''
    else:
        return found_substrings

def strCount(haystack, needle):
    return int(haystack.count(needle))

def join(items, glue, finalGlue = ''):
   entries = [str(item) for item in toIterable(items)]
   if validate.blank(finalGlue):
       return glue.join(entries)
   else:
       finalItem = entries.pop()
       return glue.join(entries) + finalGlue + finalItem

def fnPosArgCount(fn):
    sig = inspect.signature(fn)
    return sum(
        1 for param in sig.parameters.values()
        if param.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    )

def fnReqPosArgCount(fn):
    sig = inspect.signature(fn)
    return sum(
        1 for param in sig.parameters.values()
        if param.default == inspect.Parameter.empty and
           param.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    )

def to_list_dicts(data, defaults={}, *args, **kwargs):
    from ansible_collections.aybarsm.all.plugins.common import data as dot

    no_dot = kwargs.get('no_dot', False)
    ret = []

    for keyIndex in range(0, len(data[list(data.keys())[0]])):
        new_item = defaults.copy()

        for dataKey in data.keys():
            if no_dot:
                new_item[dataKey] = data[dataKey][keyIndex]
            else:
                dot.set(new_item, dataKey, data[dataKey][keyIndex])

        ret.append(new_item)

    return ret

def to_json_safe(data):
    """
    Recursively convert Ansible variables (including HostVars and HostVarsVars) into JSON-serializable primitives.
    """

    def hostvars_to_dict(hostvars_obj):
        result = {}
        for host in hostvars_obj:
            try:
                raw_vars = hostvars_obj.raw_get(host)
                result[host] = to_json_safe(raw_vars)
            except Exception as e:
                result[host] = f"<error extracting hostvars for {host}: {e}>"
        return result

    def hostvarsvars_to_dict(hvv_obj):
        try:
            return to_json_safe(hvv_obj._vars)
        except Exception as e:
            return f"<error extracting HostVarsVars: {e}>"

    # Primitives and safe types
    if isinstance(data, (str, int, float, bool)) or data is None:
        return data

    # HostVars must come before generic Mapping
    elif data.__class__.__name__ == "HostVars":
        return hostvars_to_dict(data)

    elif data.__class__.__name__ == "HostVarsVars":
        return hostvarsvars_to_dict(data)

    # Mapping (strict dict only)
    elif isinstance(data, dict):
        return {str(k): to_json_safe(v) for k, v in data.items()}

    # Sequence
    elif isinstance(data, (list, tuple)):
        return [to_json_safe(item) for item in data]

    # Known weird Ansible types: fallback to str
    elif hasattr(data, '__str__'):
        try:
            return str(data)
        except Exception:
            return "<unserializable object>"

    # Fallback
    return f"<unsupported type: {type(data)}>"

def required_dirs(paths, *args, **kwargs):
    if validate.blank(paths):
        return []

    ret = []

    is_unique = kwargs.get('unique', False)

    norm_paths = sorted(set(os.path.normpath(p) for p in paths), key=lambda p: p.count(os.sep), reverse=True)
    for path in norm_paths:
        if not any(os.path.commonpath([path, existing]) == path for existing in ret):
            ret.append(path)

    return ret

def str_start(haystack, needle):
    if validate.isString(needle) and validate.filled(needle) and not validate.strStartsWith(haystack, needle):
        return needle + haystack
    
    return haystack

def str_finish(haystack, needle):
    if validate.isString(needle) and validate.filled(needle) and not validate.strEndsWith(haystack, needle):
        return haystack + needle
    
    return haystack

def str_wrap(data, start, finish = None):
    finish = finish if validate.isString(finish) else start
    
    return str_finish(str_start(data, start), finish)

def str_cli(data, *args, **kwargs):
    if not validate.isString(data):
        return data

    as_iterable = kwargs.get('iterable', False)
    as_stripped = kwargs.get('stripped', False)
    filter_args = dot.all_except(kwargs, 'iterable', 'stripped')
    
    jinja_object = jinja.Jinja()
    ret = data.strip().strip('\'"')

    use_filter = 'from_json' if validate.strIsJson(ret) else ('from_yaml' if validate.strIsYaml(ret) else None)
    if use_filter:
        return jinja_object.filter(use_filter, ret, *args, **filter_args)
    elif as_iterable and validate.strContains(ret, ','):
        return [x for x in re.split(r',', (ret if as_stripped else data)) if x]
    else:
        return toIterable(ret if as_stripped else data) if as_iterable else (ret if as_stripped else data)

def str_wrap(data, start, finish = None):
    finish = finish if validate.isString(finish) else start
    
    return str_finish(str_start(data, start), finish)