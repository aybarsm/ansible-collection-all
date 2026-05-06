### BEGIN: Imports
import pydash
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

def _convert():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
    return Convert

def _data():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
    return Data

def _validate():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
    return Validate

def _str():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
    return Str

def _utils():
    from ansible_collections.aybarsm.all.plugins.module_utils.support.utils import Utils
    return Utils

def sentinel():
    from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
    return Sentinel

def cache_file():
    from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_file import Cache
    return Cache()

def get_cache():
    return cache_file()

def to_text(data, /, **kwargs):
    return _convert().to_text(data, **kwargs)

def to_bytes(data, /, **kwargs):
    return _convert().to_bytes(data, **kwargs)

def to_type_module(data, /):
    return _convert().to_type_module(data)

def to_type_name(data, /):
    return _convert().to_type_name(data)

def from_ts(ts = None, mod = None):
    return _convert().from_ts(ts, mod)

def from_cli(data, /, **kwargs):
    return _convert().from_cli(data, **kwargs)

def blank(data):
    return _validate().blank(data)

def filled(data):
    return not blank(data)

def truthy(data):
    return _validate().truthy(data)

def falsy(data):
    return _validate().falsy(data)

def dp(*args, **kwargs):
    return _convert().to_data_path(*args, **kwargs)

def dps(*args, unique: bool = True) -> list[str]:
    ret = [dp(key_) for key_ in args]
    return list(set(ret)) if unique else ret

def dp_segments(*args, **kwargs):
    return _convert().to_data_path_segments(*args, **kwargs)

def fsp(*args, **kwargs):
    return _convert().to_fs_path(*args, **kwargs)

def to_list(data):
    return _convert().to_list(data)

def data_keys(data):
    return _data().keys(data)

def data_values(data):
    return _data().values(data)

def data_get(data, key, default = None):
    return _data().get(data, key, default)

def data_set(data, key, value):
    return _data().set(data, key, value)

def data_unset(data, *args):
    return _data().unset(data, *args)

def data_forget(data, *args):
    return data_unset(data, *args)

def data_has(data, *args, match = 'ANY'):
    return _data().has(data, *args, match)

def data_combine(*args, **kwargs):
    return _data().combine(*args, **kwargs)

def data_uniq(data):
    return _data().uniq(data)

def data_uniq_by(data, by, /):
    return _data().uniq_by(data, by)

def data_blank(data, *args, match = 'ANY'):
    return _data().blank(data, *args, match)

def data_filled(data, *args, match = 'ALL'):
    return _data().filled(data, *args, match)

def data_push(data, *items, key = None):
    return _data().push(data, *items, key)

def data_unshift(data, *items, key = None):
    return _data().unshift(data, *items, key)

def value(data):
    return _utils().value(data)

def raise_if(condition, message, err = RuntimeError):
    return _utils().raise_if(condition, message, err)

def with_(data, callback):
    return _utils().with_(data, callback)

def tap_(data, callback):
    return _utils().tap_(data, callback)

def from_template(templar, data, /, **kwargs):
    return _convert().from_template(templar, data, **kwargs)

def is_ansible_env():
    return _validate().ansible_env()

def dump(*args, **kwargs):
    return _utils().dump(*args, **kwargs)

def dd(*args, **kwargs):
    return _utils().dd(*args, **kwargs)

def filled_or(*items):
    return _utils().filled_or(*items)

def diag(data, **kwargs):
    return _utils().diag(data, **kwargs)

def r_pprint(*args, **kwargs):
    import rich.pretty
    rich.pretty.pprint(*args, **kwargs)

def is_enumeratable(data):
    return _validate().enumeratable(data)

def fs_read(path, **kwargs):
    return _utils().fs_read(path, **kwargs)

def fs_write(path, data, **kwargs):
    return _utils().fs_write(path, data, **kwargs)

def fs_ensure_directory_exists(*paths):
    return _utils().fs_ensure_directory_exists(*paths)