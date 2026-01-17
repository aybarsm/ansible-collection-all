### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, itertools, random, 
    T, ENUMERATABLE, WhenCallback, PositiveInt, PositiveFloat, 
    App,
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support._model.misc import (
   ModeEnumeratableMerge, ModeFilter, ModeLookup, ModeMatch, ModeLookup, ModeResult, 
   ModePredicate, ModeReturns, ModeSeqInsert, ModeSeqInsertKind, FlagsSeq, ModeCollection, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Data:
    @staticmethod
    def product(*args, **kwargs):
        return itertools.product(*args, **kwargs)
    
    @staticmethod
    def _pick_or_omit(data, mod: t.Literal['pick', 'omit'], *properties):
        ret = App.Pydash.pick(data, *properties) if mod == 'pick' else App.Pydash.omit(data, *properties)
        if type(data) != type(ret):
            try:
                return type(data)(ret)
            except Exception:
                pass
            
        return ret

    @staticmethod
    def pick(data, *properties):
        return Data._pick_or_omit(data, 'pick', *properties)

    @staticmethod
    def omit(data, *properties):
        return Data._pick_or_omit(data, 'omit', *properties)
    
    @staticmethod
    def shuffle(data: t.Any) -> t.Any:
        if isinstance(data, t.Mapping):
            data = list(data.items())
            random.shuffle(data)
            return dict(data)
        else:
            return App.Pydash.shuffle(data)
    
    @staticmethod
    def sort(data: t.Any, key: t.Any = App.Sentinel.UNSET, reverse: bool = False) -> t.Any:
        kwargs = {
            'reverse': reverse
        }
        
        if key != App.Sentinel.UNSET:
            kwargs['key'] = key
        
        if isinstance(data, t.Mapping):
            return dict(sorted(data.items(), **kwargs)) #type: ignore[assignment]
        else:
            return list(sorted(data, **kwargs)) #type: ignore[assignment]
    
    # @staticmethod
    # def pick(data, *properties, **kwargs):
    #     is_pop = kwargs.get('pop', False) == True
    #     is_no_dot = kwargs.get('no_dot', False) == True
    #     missing = kwargs.pop('missing', App.Sentinel.UNSET)
    #     has_missing = App.Sentinel.is_(missing)
    #     blank = kwargs.pop('blank', App.Sentinel.UNSET)
    #     has_blank = App.Sentinel.is_(blank)
        
    #     if has_missing or has_blank:
    #         for prop in properties:
    #             prop_exists = Data.has(data, prop, **kwargs)
    #             prop_blank = App.blank(Data.get(data, prop, **kwargs))
    #             if has_missing and not prop_exists:
    #                 data = Data.set(data, prop, missing, **kwargs)
    #             elif has_blank and prop_exists and prop_blank:
    #                 data = Data.set(data, prop, blank, **kwargs)
        
    #     else:
    #         ret = App.Pydash.pick(data, *properties)
            
    #         if is_pop:
    #             for path in properties:
    #                 App.Pydash.unset(data, path)
        
    #     return ret

    class Ansible:
        @staticmethod
        def map(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.plugins.filter.core.wrapped_map')(*args, **kwargs)

        @staticmethod
        def select(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.plugins.filter.core.wrapped_select')(*args, **kwargs)

        @staticmethod
        def reject(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.plugins.filter.core.wrapped_reject')(*args, **kwargs)

        @staticmethod
        def selectattr(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.plugins.filter.core.wrapped_selectattr')(*args, **kwargs)

        @staticmethod
        def rejectattr(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.plugins.filter.core.wrapped_rejectattr')(*args, **kwargs)

### BEGIN: Arrays
    @staticmethod
    def chunk(data, size: int = 1) -> t.List[t.Sequence[t.Any]]:
        return App.Pydash.chunk(data, size)

    @staticmethod
    def compact(data) -> t.List[t.Any]:
        return App.Pydash.compact(data)

    @staticmethod
    def concat(*data) -> t.List[t.Any]:
        return App.Pydash.concat(*data)
### END: Arrays

### BEGIN: Locate
    @staticmethod
    def find(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find(data, predicate), None, default)

    @staticmethod
    def find_last(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find_last(data, predicate), None, default)
    
    @staticmethod
    def find_key(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find_key(data, predicate), None, default)
    
    @staticmethod
    def find_last_key(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find_last_key(data, predicate), None, default)
    
    @staticmethod
    def find_index(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find_index(data, predicate), -1, default)
    
    @staticmethod
    def find_last_index(data, predicate, default: t.Any = None) -> t.Any:
        return App.default(App.Pydash.find_last_index(data, predicate), -1, default)
    
    @staticmethod
    def filter(data, predicate, default: t.Any = None) -> t.Any:
        return App.Pydash.filter_(data, predicate)
        
    @staticmethod
    def reject(data, predicate) -> t.Any:
        return App.Pydash.reject(data, predicate)
    
    @staticmethod
    def __key(
        data: t.Mapping, 
        predicate: t.Union[t.Any, t.Sequence[t.Any]],
        default: t.Any, 
        condition: bool,
    ) -> t.Any:
        if callable(predicate):
            ret = [key_ for key_, val in data.items() if App.Caller.call(predicate, {'args': [val, key_]}) == condition]
        else:
            ret = Data.intersection(list(set(App.Convert.To.enumeratable(predicate))), list(data.keys()))

        return App.default(ret, [], default)        

    @staticmethod
    def filter_key(data: t.Mapping, predicate: t.Union[t.Any, t.Sequence[t.Any]], default: t.Any = []) -> t.Any:
        return Data.__key(data, predicate, default, True)

    @staticmethod
    def reject_key(data: t.Mapping, predicate: t.Union[t.Any, t.Sequence[t.Any]], default: t.Any = []) -> t.Any:
        return Data.__key(data, predicate, default, False)
    
    @staticmethod
    def __index(data: ENUMERATABLE[T], predicate: t.Union[t.Callable, int, t.Sequence[int]], default: t.Any, condition: bool) -> t.Any:
        if callable(predicate):
            ret = [key_ for key_, val in enumerate(list(data)) if App.Caller.call(predicate, {'args': [val, key_]}) == condition]
        else:
            ret = Data.intersection(list(set(App.Convert.To.enumeratable(predicate))), list(range(0, len(data))))

        return App.default(ret, [], default)
    
    @staticmethod
    def filter_index(
        data: ENUMERATABLE[T], 
        predicate: t.Union[t.Callable, int, t.Sequence[int]], 
        default: t.Any = [],
    ) -> t.Any:
        return Data.__index(data, predicate, default, True)

    @staticmethod
    def reject_index(
        data: ENUMERATABLE[T], 
        predicate: t.Union[WhenCallback, int, t.Sequence[int]], 
        default: t.Any = []
    ) -> t.Any:
        return Data.__index(data, predicate, default, False)
    
    @staticmethod
    def where(
        data, 
        predicate: t.Optional[t.Union[WhenCallback, t.Iterable[t.Any]]] = None, 
        default: t.Any = [], 
        **kwargs
    ) -> t.Any:
        is_key = kwargs.pop('key', False) == True
        is_no_dot = kwargs.pop('no_dot', False) == True
        is_reject = kwargs.pop('reject', False) == True
        is_meta = kwargs.pop('meta', False) == True
        is_fix_meta = kwargs.pop('fix_meta', False) == True

        is_first = kwargs.pop('first', False) == True
        is_last = kwargs.pop('last', False) == True
        is_only = kwargs.pop('only', False) == True        
        is_exclude = kwargs.pop('exclude', False) == True
        is_filled = kwargs.pop('filled', False) == True
        is_blank = kwargs.pop('blank', False) == True

        missing = kwargs.pop('missing', App.Sentinel.UNSET)
        blank = kwargs.pop('blank', App.Sentinel.UNSET)

        try:
            data = App.Convert.To.primitive(data, ensure_iterable=True)
        except Exception:
            raise ValueError(
                "Failed to convert data for filtering, expected iterable but got a '{0}': \n{1}"
                    .format(data.__class__.__name__, App.to_text(data))
            )
        
        is_mapping = isinstance(data, t.Mapping)

        if is_first and is_last:
            raise ValueError('First and last cannot be filtered at the same time.')
        elif is_only and is_exclude:
            raise ValueError('Only and exclude cannot be filtered at the same time.')
        elif (is_only or is_exclude) and not is_meta and App.blank(predicate):
            raise ValueError('No keys provided to be filtered.')
        elif is_meta and is_reject and is_fix_meta:
            raise ValueError('Meta fix cannot be applied when rejecting meta keys.')
        elif is_filled and is_blank:
            raise ValueError('Filled and blank cannot be filtered at the same time.')
        # elif isinstance(predicate, t.Mapping) and not is_mapping and :
        #     raise ValueError('Mapping predicate can only be applied on mapping(s).')
        # elif is_key and (is_filled or is_blank):
        #     raise ValueError('Filled and blank cannot be applied for keys.')
        # elif isinstance(predicate, t.Mapping) and not is_mapping and not is_enumeratable_mappings:
        #     raise ValueError('Mapping predicate can only be applied on mapping(s).')
        
        if App.blank(data):
            return default
        
        callbacks: set[WhenCallback] = set()
        
        if callable(predicate):
            callbacks.add(predicate)
        elif isinstance(predicate, t.Mapping):
            callbacks.add(App.Convert.To.Callable.from_mapping(predicate, **kwargs))
        
        # if is_filled:
        #     callbacks.add(lambda v, k, r: Validate.Data.filled(value))
        # elif is_blank:
        #     callbacks.add(lambda v, k, r: Validate.Data.blank(value))
        
        items = []
        if len(callbacks) == 0:
            if is_key:
                items = list(data.keys()) if is_mapping else list(range(0, len(data)))
            else:
                items = list(data.values()) if is_mapping else list(data)
        else:
            data_raw = App.to_copied(data)
            caller_raw = Data.append(App.to_copied(kwargs), '__caller.bind.annotations', data_raw)

            if is_last:
                data = Data.reverse(data)
                is_first = True
            
            data = data.items() if is_mapping else enumerate(data)
            for key_, value_ in data:
                if (is_filled and App.blank(value_)) or (is_blank and App.filled(value_)):
                    continue

                res = None
                caller_kwargs = Data.append(App.to_copied(caller_raw), '__caller.bind.annotations', value_)
                
                for callback in callbacks:
                    res = App.Caller.call(callback, {'args': [value_, key_, data_raw], 'kwargs': caller_kwargs})
                    if is_reject:
                        res = not res
                
                if res != False:
                    if is_mapping and is_meta and isinstance(key_, str) and key_.startswith('_'):
                        key_ = key_.strip('_')
                
                if res == True:
                    if is_key:
                        items.append(key_)
                    else:
                        items.append(value_)

                    if is_first:
                        break
        
        if len(items) == 0:
            return default
        
        if is_first or is_last:
            return items[0] if is_first else items[-1]
        
        return items

    @staticmethod
    def duplicates(data, iteratee = None, default: t.Any = []) -> t.Any:
        return App.default(App.Pydash.duplicates(data, iteratee), [], default)

    @staticmethod
    def get(data: t.Any, key: t.Any, default: t.Any = None, no_dot: bool = False, /) -> t.Any:
        if no_dot:
            try:
                return data.get(key, default)
            except Exception:
                pass

            try:
                return getattr(data, key, default)
            except Exception:
                pass

            try:
                return object.__getattribute__(data, key)
            except Exception:
                pass

            return default
        
        key = App.data_path(key)
        if not key == '*' and not Data.contains(key, '.*', '*.'):
            return App.Pydash.get(data, key, default)
        
        skip_ = []
        segments = key.split('.')
        for idx_, segment in enumerate(segments):
            if idx_ in skip_:
                continue
            
            if segment == '*' and len(segments) > 1 and idx_ < len(segments) - 1 and segments[idx_ + 1] != '*' and App.Validate.Data.enumeratable_of_not_mappings(data):
                _flatten = App.Pydash.flatten_depth(data, 1)
                if App.Validate.Data.enumeratable_of_mappings(_flatten):
                    data = _flatten

                data = App.Pydash.pluck(data, segments[idx_ + 1])
                skip_.append(idx_ + 1)
            elif segment == '*' and App.Validate.Data.mapping(data):
                data = list(dict(data).values())
            elif segment != '*' and App.Validate.Data.enumeratable_of_mappings(data):
                data = App.Pydash.pluck(data, segment)
            elif segment != '*' and App.Validate.Data.mapping(data):
                data = App.Pydash.get(data, segment)
            elif segment == '*':
                data = App.Pydash.flatten_depth(data, 1)
            
            if idx_ <= len(segments) - 1 and not App.Validate.Data.enumeratable(data):
                return default

        return data
### END: Locate

### BEGIN: Manipulate
    @staticmethod
    def set(data: t.Any, key: t.Any, value: t.Any, no_dot: bool = False) -> t.Any:
        if no_dot:
            is_done = False
            try:
                data[key] = value
                is_done = False
            except Exception:
                is_done = False
                try:
                    setattr(data, key, value)
                except Exception:
                    is_done = False
                    try:
                        object.__setattr__(data, key, value)
                        is_done = True
                    except Exception:
                        pass
            
            if is_done == False:
                raise RuntimeError(f'Unable to set no_dot key [{str(key)}] in data.')
            
            return data
        
        return App.Pydash.set_(data, App.data_path(key), value)

    @staticmethod
    def unset(data: t.Any, *args: t.Any, no_dot: bool = False, **kwargs) -> t.Any:
        if len(args) == 0:
            raise ValueError('Empty unset arguments provided')

        for key in args:
            if not Data.has(data, key, no_dot=no_dot):
                continue

            if no_dot:
                is_done = True
                try:
                    del data[key]
                except Exception:
                    is_done = False
                    try:
                        delattr(data, str(key))
                    except Exception:
                        is_done = False
                        try:
                            object.__delattr__(data, str(key))
                        except Exception:
                            is_done = False
                            pass
            
                if is_done == False:
                    raise RuntimeError(f'Unable to unset no_dot key [{str(key)}] in data.')
            else:
                App.Pydash.unset(data, App.data_path(key))
        
        return data
    
    @staticmethod
    def contains(
        data: t.Any,
        *args: t.Any,
        match: str | ModeMatch = ModeMatch.ANY,
    ) -> bool:
        if len(args) == 0:
            raise ValueError('Empty contains search arguments provided')
        
        match = ModeMatch.make(match)
        if isinstance(data, t.Mapping):
            data = data.values()
        
        for needle_ in args:
            res = match.early(needle_ in data)
            if res != None:
                return res
        
        return match.final()
    
    @staticmethod
    def has(
        data: t.Any,
        *args: t.Any,
        match: str | ModeMatch = ModeMatch.ANY,
        no_dot: bool = False,
    ) -> bool:
        if len(args) == 0:
            raise ValueError('Empty has search arguments provided')
        
        match = ModeMatch.make(match)

        for needle_ in args:
            if no_dot and isinstance(data, (set, frozenset, list, tuple)):
                res = needle_ in range(0, len(data))
            elif (no_dot or not isinstance(needle_, (str, int))) and App.Validate.Data.has_method(data, 'keys'):
                res = needle_ in data.keys() #type: ignore[assignment]
            elif no_dot:
                try:
                    res = hasattr(data, needle_) #type: ignore[assignment]
                except Exception:
                    res = False
                    pass
            else:
                res = App.Pydash.has(data, needle_)

            res = match.early(res)
            if res != None:
                return res
        
        return match.final()

    @staticmethod
    def pluck(data, key, /, **kwargs) -> t.List[t.Any]:
        is_filled = kwargs.pop('filled', False) == True
        is_unique = kwargs.pop('unique', False) == True
        when = kwargs.pop('when', None)

        ret = App.to_copied(data)
        if callable(when):
            ret = Data.filter(ret, when)
        
        if App.blank(ret):
            return []

        ret = App.Pydash.pluck(ret, key)
        if is_filled:
            ret = [item for item in ret if App.filled(item, **kwargs)]
        
        if is_unique:
            ret = Data.uniq(ret, is_unique)
        
        return ret  
        
    @staticmethod
    def uniq(
        data: t.Sequence[T],
        by: t.Optional[t.Union[t.Literal[True], str, t.Sequence[str], t.Callable]] = None,
    ) -> list[T]:
        
        ret = []
        seen = set()

        for key, value in enumerate(data):
            hash_ = App.Convert.To.hashed(key, value, by)
            if hash_ not in seen:
                ret.append(value)
                seen.add(hash_)
        
        return ret
    
    @staticmethod
    def uniq_by(
        data: t.Sequence[t.Mapping[t.Any, t.Any]],
        by: str | t.Sequence[str], 
        no_dot: bool = False,
    ) -> list[t.Mapping[t.Any, t.Any]]:
        ret = {}

        for item in data:
            item_hash = App.Convert.To.hash_by(item, by, no_dot)

            if item_hash not in ret:
                ret[item_hash] = item
        
        return list(ret.values())

    @staticmethod
    def __group_by_finalise(data: dict[T, T], key_holder: str) -> dict[t.Any, t.Any]:
        keys = Data.filter(
            Data.dot_keys(data),
            lambda key_: str(key_).endswith(key_holder)
        )

        if len(keys) == 0:
            return data
        
        master_check = []
        for key_ in keys:
            container_key = str(App.Str.before_last(key_, '.'))
            master_key = str(App.Str.before_last(container_key, '.'))
            
            if not master_key in master_check and not isinstance(Data.get(data, master_key), t.Mapping):
                master = App.Convert.To.enumeratable(Data.get(data, master_key))
                master = {str(idx_): val_ for idx_, val_ in enumerate(master)}
                Data.set(data, master_key, master)
            
            master_check.append(master_key)

            container = dict(Data.get(data, container_key)).copy()
            owner_key = container[key_holder]
            del container[key_holder]
            Data.unset(data, container_key)
            Data.set(data, f'{master_key}.{owner_key}', container)

        return data
        
    @staticmethod
    def group_by(data, iteratee=None) -> dict[t.Any, t.Any]:
        if isinstance(data, t.Mapping):
            key_holder = f'key_{App.Sentinel.rand(str(App.Factory.ts('long')))}'
            return (
                App.Pydash.chain(data)
                .map_(lambda val_, key_: App.tap_(val_, lambda item: Data.set(item, key_holder, key_)))
                .values()
                .group_by(iteratee)
                .apply(lambda final, key_holder=key_holder: Data.__group_by_finalise(final, key_holder))
                .value()
            )
        
        return App.Pydash.group_by(data, iteratee)

    @staticmethod
    def invert(data) -> t.Any:
        return App.Pydash.invert(data)
    
    @staticmethod
    def reverse(data) -> t.Any:
        if isinstance(data, t.Mapping):
            return dict(App.Pydash.reverse(list(data.items())))
        else:
            return App.Pydash.reverse(data)

    @staticmethod
    def walk(data, iteratee):
        return App.Pydash.collections.map_(data, iteratee)

    @staticmethod
    def walk_values_deep(data, iteratee):
        return App.Pydash.map_values_deep(data, iteratee)

    @staticmethod
    def difference(data, *others, **kwargs)-> t.List[t.Any]:        
        if len(kwargs.keys()) == 0:
            return App.Pydash.difference_with(data, *others)
        else:
            return App.Pydash.difference_by(data, *others, **kwargs)
    
    @staticmethod
    def intersperse(data, separator):
        return App.Pydash.intersperse(data, separator)
    
    @staticmethod
    def intersection(data, *others, **kwargs)-> t.List[t.Any]:
        if len(kwargs.keys()) == 0:
            return App.Pydash.intersection_with(data, *others)
        else:
            return App.Pydash.intersection_by(data, *others, **kwargs)

    @staticmethod
    def _append_or_prepend(
        data: t.Any,
        mode: str | ModeSeqInsert,
        *values: t.Any,
        key: t.Any = App.Sentinel.UNSET,
        flags: int | FlagsSeq = FlagsSeq(0),
        **kwargs,
    ) -> t.Any:
        if App.blank(values):
            return data

        mode = ModeSeqInsert.make(mode)
        if isinstance(flags, int):
            flags = FlagsSeq(flags)

        if key != App.Sentinel.UNSET:
            current = Data.get(data, key, **kwargs)
        else:
            current = data
        
        if mode == ModeSeqInsert.PREPEND:
            values = Data.reverse(values)

        for val_ in values:
            if mode == ModeSeqInsert.PREPEND:
                App.Pydash.unshift(current, val_)
            else:
                App.Pydash.push(current, val_)
        
        if flags.has(FlagsSeq.UNIQUE):
            current = App.Pydash.uniq(current)
        
        if flags.has(FlagsSeq.SORTED, FlagsSeq.SORTED_REVERSE):
            App.Pydash.sort(array=current, reverse=flags.has(FlagsSeq.SORTED_REVERSE))
        
        if key != App.Sentinel.UNSET:
            Data.set(data, key, current, **kwargs)
        
        return data
    
    @staticmethod
    def append(data: t.Any, key: t.Any, *values: t.Any, **kwargs) -> t.Any:
        return Data._append_or_prepend(data, ModeSeqInsert.APPEND, *values, key, **kwargs)
    
    @staticmethod
    def prepend(data: t.Any, key: t.Any, *values: t.Any, **kwargs) -> t.Any:
        return Data._append_or_prepend(data, ModeSeqInsert.PREPEND, *values, key, **kwargs)
    
    @staticmethod
    def __increase_or_decrease(
        data, 
        key: int | str,
        increase: bool, 
        start: int | float = 0, 
        step: PositiveInt | PositiveFloat = 1,
        strict: t.Literal['int', 'float', ''] = ''
    ) -> int | float:
        if strict == 'int':
            start = int(start)
            step = int(step)
        elif strict == 'float':
            start = float(start)
            step = float(step)

        current = Data.get(data, key, start)

        if strict == 'int':
            current = int(current)
        elif strict == 'float':
            current = float(current)

        if increase:
            current += step
        else:
            current -= step
        
        if strict == 'int':
            current = int(current)
        elif strict == 'float':
            current = float(current)
        
        Data.set(data, key, current)
        
        return current

    @staticmethod
    def increase(
        data, 
        key: int | str, 
        start: int | float = 0, 
        step: PositiveInt | PositiveFloat = 1, 
        strict: t.Literal['int', 'float', ''] = '',
    ) -> int | float:
        return Data.__increase_or_decrease(data, key, True, start, step, strict)
        
    @staticmethod
    def decrease(
        data, 
        key: int | str, 
        start: int | float = 0, 
        step: PositiveInt | PositiveFloat = 1, 
        strict: t.Literal['int', 'float', ''] = '',
    ) -> int | float:
        return Data.__increase_or_decrease(data, key, False, start, step, strict)
    
    @staticmethod
    def dot_keys(data: t.Iterable[T], prepend: list[str] = []) -> list:
        ret = []
        
        for key_, val_ in (data.items() if isinstance(data, t.Mapping) else enumerate(data)):
            current = prepend + [str(key_)]
            
            if not isinstance(val_, str) and isinstance(val_, t.Iterable):
                ret.extend(Data.dot_keys(val_, current))
            else:
                ret.append('.'.join(current))
                
        return ret

    @staticmethod
    def dot(data: ENUMERATABLE[t.Any] | t.Mapping[t.Any, t.Any], prepend: str = '', **kwargs) -> dict:
        is_main = prepend.strip() == ''
        is_main_mapping = is_main and isinstance(data, t.Mapping)
        if is_main_mapping:
            data = Data.undot(data) #type: ignore

        ret = {}
        if isinstance(data, (set, list, tuple, frozenset)):
            for key, value in enumerate(data):
                new_key = f"{prepend}{str(key)}"
                if value and (isinstance(value, t.Mapping) or isinstance(value, (set, list, tuple, frozenset))):
                    ret.update(Data.dot(value, new_key + '.'))
                else:
                    ret[new_key] = value
        elif isinstance(data, t.Mapping):
            for key, value in data.items():
                new_key = f"{prepend}{key}"
                if value and (isinstance(value, t.Mapping) or isinstance(value, (set, list, tuple, frozenset))):
                    ret.update(Data.dot(value, new_key + '.'))
                else:
                    ret[new_key] = value
        
        if is_main_mapping:
            sorted = kwargs.pop('sorted', False)
            if sorted:
                asc = kwargs.pop('asc', True)
                ret = dict(sorted(ret.items()) if asc else reversed(sorted(ret.items())))
        
        return ret

    @staticmethod
    def undot(data: t.Mapping) -> dict:
        import re
        
        data = dict(data)
        if not data:
            return data
        
        done = []
        ret = {}
        for key, value in data.items():
            if key in done:
                continue
            
            done_iter = [key]
            if isinstance(value, t.Mapping):
                Data.set(ret, key, Data.undot(value))
            elif '.' not in str(key):
                ret[key] = value
            elif re.match(r"^[-]?[0-9]+$", (App.Str.after_last(key, '.'))) != None:
                primary = App.Str.before_last(key, '.')
                pattern = '^' + re.escape(primary) + '\\.(\\d+)$'
                pattern = re.compile(pattern)
                seq_keys = [seq_key for seq_key in data.keys() if seq_key not in done and pattern.match(seq_key)]
                seq_keys.sort()
                seq = []
                for seq_key in seq_keys:
                    seq.append(data[seq_key])
                done_iter = seq_keys.copy()
                Data.set(ret, primary, seq.copy())
            else:
                Data.set(ret, key, value)
            
            done.extend(done_iter)
        
        return ret

    @staticmethod
    def sort_keys_char_count(
        data: t.Iterable[t.Any],
        char: str,
        **kwargs
    ) -> t.Any:
        asc = kwargs.pop('asc', True)
        raw = kwargs.pop('raw', False)
        if isinstance(data, t.Mapping):
            ret = sorted(dict(data).items(), key=lambda item: item[0].count(char))
        else:
            ret = sorted([item for item in list(data)], key=lambda s: s.count(char))

        if not asc:
            ret = reversed(ret)
        
        if raw:
            return ret
        
        if isinstance(data, t.Mapping):
            return dict(ret)
        else:
            return list(ret)

    @staticmethod
    def dot_sort_keys(
        data: t.Iterable[t.Any],
        **kwargs
    )-> dict|list:
        return Data.sort_keys_char_count(data, '.', **kwargs)

    @staticmethod
    def filled(data: t.Iterable[t.Any], key: str, **kwargs) -> bool:
        return App.filled(Data.get(data, key, **kwargs))

    @staticmethod
    def blank(data: t.Iterable[t.Any], key: str, **kwargs) -> bool:
        return App.blank(Data.get(data, key, **kwargs))

    @staticmethod
    def flatten(data: t.Any, levels: t.Optional[PositiveInt] = None, skip_nulls: bool = False) -> list[t.Any]:
        ret = App.Pydash.flatten_deep(data) if not levels else App.Pydash.flatten_depth(data, levels)
        
        if skip_nulls:
            ret = [_ for _ in ret if _ not in (None, 'None', 'null', 'Null')]
        # for element in data:
        #     if skip_nulls and element in (None, 'None', 'null'):
        #         continue
        #     elif isinstance(element, (str, tuple, list)):
        #         if levels is None:
        #             ret.extend(Data.flatten(element, skip_nulls=skip_nulls))
        #         elif levels >= 1:
        #             ret.extend(Data.flatten(element, levels=(int(levels) - 1), skip_nulls=skip_nulls))
        #         else:
        #             ret.append(element)
        #     else:
        #         ret.append(element)

        return ret

    @staticmethod
    def merge_hash(
        x: t.Any, 
        y: t.Any,
        recursive: bool = False, 
        list_merge: ModeEnumeratableMerge | str = ModeEnumeratableMerge.REPLACE,
    ):
        list_merge = ModeEnumeratableMerge.make(list_merge)

        errors_ = {}
        classes_ = {
            'x': x.__class__.__name__, 
            'y': y.__class__.__name__,
        }

        try:
            x = App.Convert.To.mutable_mapping(x)
        except Exception:
            errors_['x'] = App.to_text(x)
            pass
        
        try:
            y = App.Convert.To.mutable_mapping(y)
        except Exception:
            errors_['y'] = App.to_text(y)
            pass
        
        if len(errors_.keys()) > 0:
            raise ValueError(
                "Failed to combine variables, expected dicts but got a '{0}' and a '{1}': \n{2}\n{3}"
                    .format(classes_['x'], classes_['y'], errors_.get('x', App.to_text(x)), errors_.get('y', App.to_text(y)))
            )
        
        if x == {} or x == y:
            return y.copy()
        if y == {}:
            return x

        x = x.copy()

        if not recursive and list_merge == ModeEnumeratableMerge.REPLACE:
            x.update(y)
            return x

        for key, y_value in y.items():
            if key not in x:
                x[key] = y_value
                continue

            x_value = x[key]

            if isinstance(x_value, t.MutableMapping) and isinstance(y_value, t.MutableMapping):
                if recursive:
                    x[key] = Data.merge_hash(x_value, y_value, recursive, list_merge)
                else:
                    x[key] = y_value
                continue

            if isinstance(x_value, t.MutableSequence) and isinstance(y_value, t.MutableSequence):
                if list_merge == ModeEnumeratableMerge.REPLACE:
                    x[key] = y_value
                elif list_merge == ModeEnumeratableMerge.APPEND:
                    x[key] = x_value + y_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.PREPEND:
                    x[key] = y_value + x_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.APPEND_RP:
                    x[key] = [z for z in x_value if z not in y_value] + y_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.PREPEND_RP:
                    x[key] = y_value + [z for z in x_value if z not in y_value] #type: ignore
                continue

            x[key] = y_value

        return x

    @staticmethod
    def combine(
        *args,
        recursive: bool = False,
        list_merge: ModeEnumeratableMerge | str = ModeEnumeratableMerge.REPLACE,
        reverse: bool = False,
    ):
        if len(args) == 0:
            return {}

        args = list(args)
        if reverse:
            args.reverse()

        dicts = Data.flatten(args, levels=1, skip_nulls=True)

        if len(dicts) == 1:
            return dicts[0]

        dicts = reversed(dicts)
        result = next(dicts)
        for dictionary in dicts:
            result = Data.merge_hash(dictionary, result, recursive, list_merge)

        return result

    @staticmethod
    def combine_match(
        data: str,
        items: t.Mapping[str, t.Any] | ENUMERATABLE[t.Mapping[str, t.Any]], 
        attribute: str,
        *args, 
        **kwargs
    ):
        import re
        is_prepare = kwargs.pop('prepare', False)
        items = [items] if isinstance(items, t.Mapping) else items #type: ignore

        ret = []

        for item in items:
            pattern = Data.get(item, attribute)
            if not isinstance(pattern, str) or pattern.strip() == '':
                continue
                
            if is_prepare:
                pattern = f'^{pattern}' if not pattern.startswith('^') else pattern
                pattern = f'{pattern}$' if not pattern.endswith('$') else pattern
                
            if re.match(rf"{pattern}", data):
                ret.append(item)
        
        if len(args) > 0:
            ret.extend(list(args))

        return Data.combine(*ret, **kwargs)
    
    @staticmethod
    def combine_by(
        data: t.Sequence[t.Mapping[t.Any, t.Any]],
        by: str | t.Sequence[str], 
        no_dot: bool = False,
        **kwargs
    ) -> list[t.Mapping[t.Any, t.Any]]:
        hash_ = {}

        for item in data:
            item_hash = App.Convert.To.hash_by(item, by, no_dot)

            if item_hash not in hash_:
                hash_[item_hash] = []
            
            hash_[item_hash].append(item)
        
        return [items_[0] if len(items_) == 1 else Data.combine(*items_, **kwargs) for items_ in hash_.values()]

    @staticmethod
    def map(
        data: ENUMERATABLE[t.Any], 
        callback: t.Callable, 
    ) -> list:
        
        return [App.Caller.call(callback, {'args': [val_, key_]}) for key_, val_ in enumerate(data)]

    @staticmethod
    def keys(
        data: t.Iterable[t.Any],
        **kwargs
    ) -> t.Any:
        

        ret = []
        is_mapping = isinstance(data, t.Mapping)
        replace = kwargs.pop('replace', {})
        no_dot = kwargs.pop('no_dot', False)

        for item in App.Convert.To.enumeratable(data):
            item_new = App.to_copied(item)
        
            for replacement in replace.get('keys', []):
                if not isinstance(replacement, (set, tuple, list)) or len(replacement) < 2:
                    raise ValueError('Key replacement requires at least 2 elements')
                
                replacement = list(replacement)
                key_from = replacement[0]
                key_to = replacement[1]
                if key_from == key_to:
                    continue

                key_default = App.Sentinel.UNSET
                key_exists = (no_dot and key_from in item_new) or (not no_dot and Data.has(item_new, key_from))

                if len(replacement) > 2:
                    key_default = replacement[2]

                value_new = key_default
                if key_exists and no_dot:
                    value_new = item_new[key_from]
                elif key_exists and not no_dot:
                    value_new = Data.get(item_new, key_from)
                
                if value_new == App.Sentinel.UNSET:
                    continue

                if no_dot:
                    item_new[key_to] = value_new
                else:
                    Data.set(item_new, key_to, value_new)

                if key_exists and replace.get('remove_replaced', True) != False:
                    if no_dot:
                        del item_new[key_from]
                    else:
                        Data.unset(item_new, key_from)
                
            ret.append(item_new)

        return ret[0] if is_mapping else ret
    
    # @staticmethod
    # def search(
    #     data: t.Any,
    #     predicate: t.Any,
    #     /, 
    #     mode: str | ModeFilter = ModeFilter.SELECT,
    #     look: str | ModeLookup = ModeLookup.VALUE,
    #     returns: str | ModeReturns = ModeReturns.VALUE,
    #     result: str | ModeResult = ModeResult.ALL,
    #     match: str | ModeMatch = ModeMatch.ANY,
    #     default: t.Any = App.Sentinel.UNSET,
    #     **kwargs,
    # ) -> t.Any:
    #     predicator = ModePredicate.resolve(predicate)
    #     raise_if(
    #         predicator == ModePredicate.UNKNOWN,
    #         f'Unknown predicate [{predicate!r}] for data search'
    #     )

    #     mode = ModeFilter.make(mode)
    #     look = ModeLookup.make(look)
    #     returns = ModeReturns.make(returns)
    #     result = ModeResult.make(result)
    #     match = ModeMatch.make(match)

    #     if default == App.Sentinel.UNSET:
    #         default = returns.default(data)
        
    #     kwargs = dict(kwargs)
    #     ret, search_in = [], []

    #     if predicator != ModePredicate.CALLABLE:
    #         search_in = look.search_in(predicate)

    #     for key_, val_ in (reversed(tuple(App.Pydash.helpers.iterator(data))) if result == ModeResult.LAST else App.Pydash.helpers.iterator(data)): #type: ignore[assignment]
    #         if predicator == ModePredicate.CALLABLE:
    #             cond = App.Caller.call(predicate, {'args': [val_, key_], 'kwargs': kwargs})
    #         else:
    #             cond = Data.contains(search_in, *look.contains(val_, key_), match)
            
    #         if cond == True:
    #             if result != ModeResult.ALL and mode == ModeFilter.SELECT:
    #                 return returns.result(val_, key_)
                
    #             ret.append(key_)
            
    #         if len(ret) > 0 and result != ModeResult.ALL:
    #             break
        
    #     if blank(ret):
    #         return default

    #     if mode == ModeFilter.DISCARD:
    #         ret = Data.difference(App.Pydash.keys(data), ret)
        
    #     if returns == ModeReturns.KEY:
    #         return ret
    #     elif returns == ModeReturns.VALUE:
    #         return App.Pydash.values(ret)
    #     else:
    #         return ret

    # @staticmethod
    # def _q_iteration(

    # @staticmethod
    # def search(
    #     data: t.Any,
    #     predicate: t.Any,
    #     /,
    #     mode: str | ModeFilter = ModeFilter.SELECT,
    #     look: str | ModeLookup = ModeLookup.ANY,
    #     returns: str | ModeReturns = ModeReturns.VALUE,
    #     result: str | ModeResult = ModeResult.ALL,
    #     default: t.Any = App.Sentinel.UNSET,
    #     **kwargs,
    # ) -> t.Any:
    #     predicator = ModePredicate.resolve(predicate)
    #     raise_if(
    #         predicator == ModePredicate.UNKNOWN,
    #         f'Unknown predicate [{predicate!r}] for data search'
    #     )

    #     mode = ModeFilter.make(mode)
    #     look = ModeLookup.make(look)
    #     returns = ModeReturns.make(returns)
    #     result = ModeResult.make(result)
    #     source = ModeCollection.resolve(data)

    #     if default == App.Sentinel.UNSET:
    #         default = returns.default(data)
        
    #     iteratee = App.Pydash.iteratee(data)
        
    #     kwargs = dict(kwargs)
    #     results = []
    #     for key_, val_ in (reversed(tuple(iteratee)) if result == ModeResult.LAST else iteratee): #type: ignore[assignment]
    #         if predicator == ModePredicate.CALLABLE:
    #             result = App.Caller.call(predicate, {'args': [val_, key_], 'kwargs': kwargs})
    #         # elif source == ModeCollection.SEQ and predicator == ModePredicate.SEQ:
                
    #         # elif source == ModeCollection.SEQ and predicator == ModePredicate.MAP:
    #         # elif source == ModeCollection.MAP and predicator == ModePredicate.SEQ:
    #         # elif source == ModeCollection.MAP and predicator == ModePredicate.MAP:
            
    #         # item = ModeCollection.resolve(val_)

    #         if result == True:
    #             results.append(returns.result(val_, key_))
        
    #     if blank(results):
    #         return default
        
        # pipe = None

        # if mode == ModeFilter.SELECT and result == ModeResult.ALL and returns == ModeReturns.VALUE:
        #     callback = Data.filter
        # elif mode == ModeFilter.SELECT and result == ModeResult.FIRST and returns == ModeReturns.VALUE:
        #     callback = Data.find
        # elif mode == ModeFilter.SELECT and result == ModeResult.LAST and returns == ModeReturns.VALUE:
        #     callback = Data.find_last
        # elif mode == ModeFilter.SELECT and result == ModeResult.ALL and returns == ModeReturns.KEY:
        #     callback = Data.filter_key if is_map else Data.filter_index
        # elif mode == ModeFilter.SELECT and result == ModeResult.FIRST and returns == ModeReturns.KEY:
        #     callback = Data.find_key if is_map else Data.find_index
        # elif mode == ModeFilter.SELECT and result == ModeResult.LAST and returns == ModeReturns.KEY:
        #     callback = Data.find_last_key if is_map else Data.find_last_index
        
        # elif mode == ModeFilter.REJECT and result == ModeResult.ALL and returns == ModeReturns.VALUE:
        #     callback = Data.reject
        # elif mode == ModeFilter.REJECT and result == ModeResult.FIRST and returns == ModeReturns.VALUE:
        #     callback = Data.find_key if is_map else Data.find_index
        #     pipe = lambda ret, data: Data.omit(data, *App.Convert.To.enumeratable(ret))
        # elif mode == ModeFilter.REJECT and result == ModeResult.LAST and returns == ModeReturns.VALUE:
        #     callback = Data.find_last_key if is_map else Data.find_last_index
        #     pipe = lambda ret, data: Data.omit(data, *App.Convert.To.enumeratable(ret))
        # elif mode == ModeFilter.REJECT and result == ModeResult.ALL and returns == ModeReturns.KEY:
        #     callback = Data.filter_key if is_map else Data.filter_index
        #     # pipe = lambda ret, data: Data.difference()
        # elif mode == ModeFilter.REJECT and result == ModeResult.FIRST and returns == ModeReturns.KEY:
        #     callback = Data.filter_key if is_map else Data.filter_index
        # elif mode == ModeFilter.REJECT and result == ModeResult.LAST and returns == ModeReturns.KEY:
        #     callback = Data.filter_key if is_map else Data.filter_index
        # else:
        #     raise ValueError(f'Data locate combination could not be resolved: Mode: {mode!r} | Result: {result!r} | Returns: {returns!r}')
        
        # ret = App.Caller.call(callback, {'args': call_args, 'kwargs': kwargs})

        # if callable(pipe):
        #     ret = App.Caller.call(pipe, {'args': [], 'kwargs': {'ret': ret, 'data': App.to_copied(data), 'is_map': is_map}})

        # return ret


