from __future__ import annotations
import os, re, json
from ansible.errors import AnsibleFilterError
from ansible_collections.aybarsm.all.plugins.common import jinja, helper
from ansible.template.native_helpers import AnsibleUndefined

def jinjaTest(*args, **kwargs):
    jinjaObj = jinja.Jinja()

    return jinjaObj.test(*args, **kwargs)

def jinjaTestDynamic(*args, **kwargs):
    jinjaObj = jinja.Jinja()

    return jinjaObj.testDynamic(*args, **kwargs)

def isTruthy(data):
    return jinjaTest('truthy', data)

def isFalsy(data):
    return jinjaTest('falsy', data)

def isOmitted(data):
    return isString(data) and data.startswith('__omit_place_holder__')

def isEven(data):
    return jinjaTest('even', data)

def isOdd(data):
    return jinjaTest('odd', data)

def isBlank(data):
    if isString(data) and data.strip() == '':
        return True
    elif isIterable(data) and len(data) == 0:
        return True
    elif isDict(data) and len(data.keys()) == 0:
        return True
    elif data is None:
        return True
    elif isinstance(data, AnsibleUndefined):
        return True
    elif isOmitted(data):
        return True
    
    return False

def blank(data):
    return isBlank(data)

def isFilled(data):
    return not isBlank(data)

def filled(data):
    return not isBlank(data)

def isList(data):
    return isinstance(data, list)

def isTuple(data):
    return isinstance(data, tuple)

def isIterable(data):
    return isList(data) or isTuple(data)

def isDict(data):
    return isinstance(data, dict)

def isHostVars(data):
    return type(data).__name__ == 'HostVars'

def isHostVarsVars(data):
    return type(data).__name__ == 'HostVarsVars'

def isAnsibleMapping(data):
    return isHostVars(data) or isHostVarsVars(data)

def isMapping(data):
    return not isinstance(data, (int, float, str, list, tuple, set))

def isString(data):
    return isinstance(data, str)

def isStringDigit(data):
    return isString(data) and data.isdigit()

def isInt(data):
    return isinstance(data, int)

def isFloat(data):
    return isinstance(data, float)

def isBool(data):
    return isinstance(data, bool)

def isNone(data):
    return data is None

def isCallable(data):
    return callable(data)

def isListOfDicts(data):
    return isList(data) and all(isDict(item) for item in data)

def isListofLists(data):
    return isList(data) and all(isList(item) for item in data)

def isLisOfTuples(data):
    return isList(data) and all(isTuple(item) for item in data)

def isDictOfLists(data):
    return isDict(data) and all(isList(item) for item in data.values())

def isDictOfDicts(data):
    return isDict(data) and all(isDict(item) for item in data.values())

def isListOfStrings(data):
    return isList(data) and all(isString(item) for item in data)

def isTupleOfStrings(data):
    return isTuple(data) and all(isString(item) for item in data)

def isIterableOfStrings(data):
    return isIterable(data) and all(isString(item) for item in data)

def isIterableOfDicts(data):
    return isIterable(data) and all(isDict(item) for item in data)

def isLengthMatch(*args):
    return len(args) > 1 and all((isList(item) or isTuple(item)) and len(item) == len(args[0]) for item in args)

def dictDataManipulateKeyValue(key, value):
    if isIterable(key) and not isIterable(value):
        raise AnsibleFilterError('dictDataManipulateKeyValue: Key is iterable but value is not.')
    elif isIterable(key) and isIterable(value) and not isLengthMatch(key, value):
        raise AnsibleFilterError('dictDataManipulateKeyValue: Wen key and value are iterable, they should have the same length.')
    
    return True

def dictDataManipulateArgs(args):
    if not isEven(len(args)):
        raise AnsibleFilterError('dictDataManipulateArgs: The number of key and value pairs should be equal.')
    elif not isListOfStrings(args[::2]) and not isTupleOfStrings(args[::2]):
        raise AnsibleFilterError('dictDataManipulateArgs: Keys should be strings.')
    
    return True

def list_or_tuple(data, attrName):
    if not isList(data) and not isTuple(data):
        raise AnsibleFilterError(f"{attrName} should be list or tuple")

def list_of_dicts(data, attrName):
    if not isListOfDicts(data):
        raise AnsibleFilterError(f"{attrName} should be list of dictionaries. {type(data).__name__} given.")

def dict_of_lists(data, attrName):
    if not (isDict(data) and all(isList(item) for item in data.values())):
        raise AnsibleFilterError(f"{attrName} should be dictionary of lists")

def dict_or_list_of_dicts(data, attrName):
    if not (isDict(data) or isListOfDicts(data)):
        raise AnsibleFilterError(f"{attrName} should be dictionary or list of dictionaries")

def string(data, attrName):
    if not isString(data):
        raise AnsibleFilterError(f"{attrName} should be string")

def list_of_strings(data, attrName):
    if not (isList(data) or all(isinstance(item, str) for item in data)):
        raise AnsibleFilterError(f"{attrName} should be list of strings")

def list_of_lists_or_tuples(data, attrName):
    if not (isList(data) and all(isList(item) or isTuple(item) for item in data)):
        raise AnsibleFilterError(f"{attrName} should be list of lists or tuples")

def dict_or_list(data, attrName):
    if not (isDict(data) or isList(data)):
        raise AnsibleFilterError(f"{attrName} should be dictionary or list")

def dict_or_list_or_tuple(data, attrName):
    if not (isDict(data) or isList(data) or isTuple(data)):
        raise AnsibleFilterError(f"{attrName} should be dictionary or list or tuple")

def _check_required(data, check):
    req = check.lower().replace('_', '').replace('-', '')

    match req:
        case 'list':
            return isList(data)
        case 'tuple':
            return isTuple(data)
        case 'dict':
            return isDict(data)
        case 'string':
            return isString(data)
        case 'int' | 'integer':
            return isInt(data)
        case 'float':
            return isFloat(data)
        case 'bool' | 'boolean':
            return isBool(data)
        case 'none':
            return isNone(data)
        case 'listoflists' | 'listoflist':
            return isListofLists(data)
        case 'listofdicts' | 'listofdict':
            return isListOfDicts(data)
        case 'listofstrings' | 'listofstring':
            return isListOfStrings(data)
        case 'iterable':
            return isIterable(data)
        case 'iterableofstrings':
            return isIterableOfStrings(data)
        case 'listoftuples' | 'listoftuple':
            return isLisOfTuples(data)
        case 'listofbooleans' | 'listofboolean' | 'listofbools' | 'listofbool':
            return all(isBool(item) for item in data)
        case 'tupleofstrings' | 'tupleofstring':
            return isTupleOfStrings(data)
        case 'dictoflists' | 'dictoflist':
            return isDictOfLists(data)
        case 'dictofdicts' | 'dictofdict':
            return isDictOfDicts(data)
        case 'iterableofdicts':
            return isIterableOfDicts(data)
        case _:
            raise AnsibleFilterError(f"require, {req} is not a valid type to check.")

def require(required, data, *args, **kwargs):
    if not (isString(required) or isIterableOfStrings(required)):
        raise AnsibleFilterError(f"validate.require, required must be string or iterable of strings, {type(required).__name__} given.")
    
    attr = kwargs.get('attr', '')
    fn = kwargs.get('fn', '')
    all = kwargs.get('all', False) == True

    results = []
    for req in helper.toIterable(required):
        results.append(_check_required(data, req))

        if results[-1] and not all:
            break
    
    res = all(results) if all else any(results)

    if not res and not blank(attr):
        msg = [
            '' if blank(fn) else f"{fn} :",
            attr,
            'must be',
            helper.join(required, ',', ', or '),
            type(data).__name__,
            'given.'
        ]
        raise AnsibleFilterError(helper.join(msg, ' '))
    
    return False

def required(required, data, *args, **kwargs):
    return require(required, data, *args, **kwargs)

def strIsInt(data):
    return re.match(r"^[-]?[0-9]+$", str(data))

def strIsUnsignedInt(data):
    return re.match(r"^[0-9]+$", str(data))

def strIsNumeric(data):
    return re.match(r"^[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)$", str(data))

def strIsJson(data, type='any'):
    if not isString(data):
        return False

    try:
        parsedData = json.loads(data)
        if type == 'object':
            return isDict(parsedData)
        elif type == 'array':
            return isList(parsedData)
        return True
    except (ValueError, TypeError):
        return False

def strContains(haystack, needle):
    return needle in haystack

def strStartsWith(haystack, needle):
    return haystack.startswith(needle)

def strEndsWith(haystack, needle):
    return haystack.endswith(needle)

def str_is_regex(haystack, patterns, *args, **kwargs):
    is_cli = kwargs.get('cli', False)
    is_all = kwargs.get('all', False)
    is_escape = kwargs.get('escape', False)
    is_prepare = kwargs.get('prepare', False)

    if is_cli and isString(patterns):
        patterns = helper.str_cli(patterns)
    
    if isBlank(patterns):
        return True

    for pattern in helper.toIterable(patterns):
        if is_escape:
            pattern = re.escape(pattern)
        
        if is_prepare:
            pattern = helper.str_wrap(pattern, '^', '$')
        
        res = re.match(rf"{pattern}", haystack)

        if not is_all and res:
            return True
        elif is_all and not res:
            return False
    
    return is_all

def path_exists(path):
    return os.path.exists(path)

def file_exists(path, **kwargs):
    if kwargs.get('realpath', False):
        path = os.path.realpath(path)

    return path_exists(path) and os.path.isfile(path)

def dir_exists(path, **kwargs):
    if kwargs.get('realpath', False):
        path = os.path.realpath(path)

    return path_exists(path) and os.path.isdir(path)

def isAnyIterable(data):
    return isList(data) or isTuple(data) or isDict(data)

def type_of(data, check):
    req = check.lower().replace('_', '').replace('-', '')

    match req:
        case 'list':
            return isList(data)
        case 'tuple':
            return isTuple(data)
        case 'dict':
            return isDict(data)
        case 'string':
            return isString(data)
        case 'int' | 'integer':
            return isInt(data)
        case 'float':
            return isFloat(data)
        case 'bool' | 'boolean':
            return isBool(data)
        case 'none':
            return isNone(data)
        case 'listoflists' | 'listoflist':
            return isListofLists(data)
        case 'listofdicts' | 'listofdict':
            return isListOfDicts(data)
        case 'listofstrings' | 'listofstring':
            return isListOfStrings(data)
        case 'iterable':
            return isIterable(data)
        case 'anyiterable':
            return isAnyIterable(data)
        case 'iterableofstrings':
            return isIterableOfStrings(data)
        case 'listoftuples' | 'listoftuple':
            return isLisOfTuples(data)
        case 'listofbooleans' | 'listofboolean' | 'listofbools' | 'listofbool':
            return all(isBool(item) for item in data)
        case 'tupleofstrings' | 'tupleofstring':
            return isTupleOfStrings(data)
        case 'dictoflists' | 'dictoflist':
            return isDictOfLists(data)
        case 'dictofdicts' | 'dictofdict':
            return isDictOfDicts(data)
        case 'iterableofdicts':
            return isIterableOfDicts(data)
        case 'hostvars':
            return isHostVars(data)
        case 'hostvarsvars':
            return isHostVarsVars(data)
        case _:
            raise AnsibleFilterError(f"require, {req} is not a valid type to check.")
        
def strIsYaml(data, type='any'):
    if not isString(data):
        return False

    try:
        import yaml
        parsedData = yaml.load(data)
        if type == 'object':
            return isDict(parsedData)
        elif type == 'array':
            return isList(parsedData)
        return True
    except (BaseException):
        return False