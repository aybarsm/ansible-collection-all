### BEGIN: Imports
import typing as t
import re
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    data_uniq, sentinel, filled, to_list, blank, dump, 
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeFilter
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Str:
### BEGIN: Locate
    @staticmethod
    def find(data: str, needle: str, reverse: bool = False, before: bool = True, **kwargs) -> str:
        default = str(kwargs.pop('default', sentinel().UNSET))

        index = data.rfind(needle) if reverse else data.find(needle)
        ret = str(data if index == -1 else (data[:index] if before else data[index + len(needle):]))
        return default if default != sentinel().UNSET and ret == data else ret

    @staticmethod
    def before(data: str, needle: str, **kwargs)-> str:
        return Str.before_first(data, needle, **kwargs)
    
    @staticmethod
    def after(data: str, needle: str, **kwargs)-> str:
        return Str.after_first(data, needle, **kwargs)
    
    @staticmethod
    def before_first(data: str, needle: str, **kwargs)-> str:
        return Str.find(data, needle, **kwargs)
        
    @staticmethod
    def before_last(data: str, needle: str, **kwargs)-> str:
        return Str.find(data, needle, reverse = True, **kwargs)
    
    @staticmethod
    def after_first(data: str, needle: str, **kwargs)-> str:
        return Str.find(data, needle, reverse = False, before = False, **kwargs)

    @staticmethod
    def after_last(data: str, needle: str, **kwargs)-> str:
        return Str.find(data, needle, reverse = True, before = False, **kwargs)

    @staticmethod
    def matches(
        data: t.Union[str, t.Sequence[str]], 
        patterns: t.Union[str, t.Sequence[str]], 
        **kwargs
    ) -> t.Union[str, list[str]]:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
        cli_ = kwargs.get('cli', False) == True
        all_ = kwargs.get('all', False) == True
        prepare_ = kwargs.get('prepare', False) == True
        escape_data_ = kwargs.get('escape_data', False) == True
        escape_pattern_ = kwargs.get('escape_pattern', False) == True
        first_ = kwargs.get('first', False) == True
        from_cli_kwargs_ = {
            'split': kwargs.pop('split', False) == True,
            'separator': kwargs.pop('separator', ','),
            'split_filled': kwargs.pop('split_filled', False) == True,
            'maxsplit': kwargs.pop('maxsplit', None),
            'strip': kwargs.pop('strip', False) == True,
            'strip_quotes': kwargs.pop('strip_quotes', False) == True,
            'as_list': True
        }
        
        patterns = to_list(patterns)
        
        if len(patterns) == 0:
            return []
        
        if cli_:
            patterns = Data.pydash().flat_map(
                patterns, 
                lambda entry: Convert.from_cli(entry, **from_cli_kwargs_)
            )
        
        data = to_list(data)
        
        ret = []

        for idx, entry in enumerate(data):
            if escape_data_:
                entry = re.escape(entry)
            
            for pattern in patterns:
                if escape_pattern_:
                    pattern = re.escape(pattern)
                
                if prepare_:
                    pattern = Str.wrap(pattern, '^', '$')
                
                res = re.match(rf"{pattern}", entry) != None

                if not all_ and res:
                    ret.append(data[idx])
                    break
                elif all_ and not res:
                    break
            
            if first_ and len(ret) > 0:
                break
        
        if first_ and len(ret) > 0:
            return ret[0]

        return ret
### END: Locate

### BEGIN: Manipulate
    @staticmethod
    def _start_or_finish(haystack: str, needle: str, start: bool)-> str:
        if haystack.strip() == '' or needle.strip() == '' or (start and haystack.startswith(needle)) or (not start and haystack.endswith(needle)):
            return haystack
        
        return f'{needle}{haystack}' if start else f'{haystack}{needle}'

    @staticmethod
    def start(haystack: str, needle: str)-> str:
        return Str._start_or_finish(haystack, needle, True)

    @staticmethod
    def finish(haystack: str, needle: str)-> str:
        return Str._start_or_finish(haystack, needle, False)

    @staticmethod
    def wrap(haystack: str, prefix: str, suffix: str)-> str:
        haystack = Str.start(haystack, prefix)
        return Str.finish(haystack, suffix)

    @staticmethod
    def quote(haystack: str, single: bool = True)-> str:
        return Str.wrap(haystack, ("'" if single else '"'), ("'" if single else '"'))

    @staticmethod
    def chop_both(data: str, *args: str)-> str:
        for n in args:
            data = Str.chop_end(Str.chop_start(data, n), n)
        return data

    @staticmethod
    def chop_start(data: str, *args: str)-> str:
        for n in args:
            if data.startswith(n):
                return data[len(n):]
        return data

    @staticmethod
    def chop_end(data: str, *args: str)-> str:
        for n in args:
            if data.endswith(n):
                return data[:-len(n)]
        return data

    @staticmethod
    def escape_quotes(haystack: str, double: bool = True)-> str:
        if double:
            return re.sub(r'(?<!\\)"', r'\"', haystack)
        else:
            return re.sub(r"(?<!\\)'", r"\'", haystack)

    @staticmethod
    def remove_empty_lines(data: str) -> str:
        return re.sub(r'(\n\s*){2,}', '\n', re.sub(r'^\s*[\r\n]+|[\r\n]+\s*\Z', '', data))
    
    @staticmethod
    def split(data: str, sep: str, *, no_empty: bool = False) -> list[str]:
        ret = data.split(sep)
        
        if no_empty:
            ret = [_ for _ in ret if filled(_)]
        
        return ret

    @staticmethod
    def pad(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        padding = kwargs.pop('pad')
        if padding not in ['left', 'right', 'both']:
            raise ValueError(f'Invalid padding type [{padding}]. Available: left, right, both')

        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        count = max([count, 0])
        data = str(Convert.to_text(data))
        is_strip = kwargs.pop('strip', True) != False
        is_dent = kwargs.pop('dent', False) == True

        if is_strip:
            data = data.strip()
                
        if is_dent:
            padding = 'left' if padding == 'right' else ('right' if padding == 'left' else padding)
            count += len(data)
        
        if padding == 'left':
            return str(data).ljust(count, char)
        elif padding == 'right':
            return str(data).rjust(count, char)
        else:
            return str(data).center(count, char)

    @staticmethod
    def ljust(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        kwargs['pad'] = 'left'
        return Str.pad(data, count, char, **kwargs)

    @staticmethod
    def rjust(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        kwargs['pad'] = 'right'
        return Str.pad(data, count, char, **kwargs)

    @staticmethod
    def center(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        kwargs['pad'] = 'both'
        return Str.pad(data, count, char, **kwargs)

    @staticmethod
    def pad_left(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        return Str.ljust(data, count, char, **kwargs)

    @staticmethod
    def pad_right(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        return Str.rjust(data, count, char, **kwargs)

    @staticmethod
    def pad_both(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        return Str.rjust(data, count, char, **kwargs)
    
    @staticmethod
    def split(
        data: str,
        separator: str,
        **kwargs, 
    ) -> list[str]:
        if blank(data):
            return []

        if separator == '':
            return list(data)
        
        is_no_empty = kwargs.pop('no_empty', None) == True
        is_no_blank = kwargs.pop('no_blank', None) == True
        is_no_blank_ = is_no_empty or is_no_blank
        maxsplit = kwargs.pop('maxsplit', None)
        maxsplit = -1 if maxsplit == None else max(maxsplit, -1)

        ret = data.split(sep=separator, maxsplit=maxsplit)

        if is_no_blank_:
            ret = [part for part in ret if part.strip() != '']
        
        return ret

    
    @staticmethod
    def lines(data: t.Optional[str], *, no_empty: bool = False) -> list[str]:
        if data == None or data.strip() == '':
            return []
        
        ret = data.splitlines()
        
        if no_empty:
            ret = [_ for _ in ret if re.sub(r'\s+', ' ', str(_).strip()).strip() != '']

        return ret
    
    @staticmethod
    def whitespaces(
        data: t.Optional[str], 
        *, 
        no_empty: bool = False,
        maximum: t.Optional[int] = None,
    ) -> list[str]:
        if data == None or data.strip() == '':
            return []
        
        maximum = max(maximum, 1) if maximum else maximum

        ret = data.split(' ')
        if no_empty:
            ret = [_ for _ in ret if re.sub(r'\s+', ' ', str(_).strip()).strip() != '']
        
        return ret[:maximum] if maximum else ret
    
    @staticmethod
    def strip(
        data: str, 
        chars: t.LiteralString | None = None,
        *more: str,
    ) -> str:
        ret = data.strip(chars) if chars else data.strip()

        for item in more:
            if len(item) > 1:
                ret = Str.chop_both(ret, item)
            else:
                ret = ret.strip(item)
            
            ret = ret.strip(chars) if chars else ret.strip()
        
        return ret.strip(chars) if chars else ret.strip()
    
    @staticmethod
    def duplicates(data: str, *of: str,) -> str:
        ret = data

        for item in data_uniq(of):
           ret = re.sub(fr'{re.escape(item)}+', item, ret)
        
        return ret
    
    @staticmethod
    def sub(
        data: str,
        replacement: str,
        filter: t.Union[str, ModeFilter],
        *of: str,
        count: int = 0,
        alpha: t.Optional[bool] = None,
        numeric: t.Optional[bool] = None,
        alpha_lower: t.Optional[bool] = None,
        alpha_upper: t.Optional[bool] = None,
    ) -> str:
        filter = ModeFilter.make(filter)
        of_ = to_list(of)
        alpha_lower = alpha == True or alpha_lower == True
        alpha_upper = alpha == True or alpha_upper == True
        
        if alpha_lower:
            of_.append('a-z')

        if alpha_upper:
            of_.append('A-Z')
        
        if numeric:
            of_.append('0-9')
        
        if blank(of_):
            return data
        
        sub_ = []
        for item in data_uniq(of_):
            if isinstance(item, str) and len(item) == 1:
                sub_.append(re.escape(item))
            else:
                sub_.append(item)
        
        if filter == ModeFilter.NOT_MATCHES:
            sub_.insert(0, '^')
        
        return re.compile(f'[{''.join(sub_)}]').sub(replacement, data, count)

    @staticmethod
    def select(data: str, *of: str, **kwargs) -> str:
        return Str.sub(data, '', ModeFilter.NOT_MATCHES, *of, **kwargs)
    
    @staticmethod
    def discard(data: str, *of: str, **kwargs) -> str:
        return Str.sub(data, '', ModeFilter.MATCHES, *of, **kwargs)
        
### END: Manipulate

### BEGIN: Factory
    @staticmethod
    def repeat(data: str, times: int = 1, as_list: bool = False) -> t.Union[str, list[str]]:
        ret = [data for _ in range(max(times, 1))]
        return ret if as_list else ''.join(ret)
### END: Factory

### BEGIN: Cases
    @staticmethod
    def case_prepare(data: str, /, identifier: str = '([A-Z])') -> list[str]:
        ret = Str.sub(data, ' ', ModeFilter.NOT_MATCHES, alpha=True, numeric=True)
        ret = re.sub(rf'{identifier}', r' \1', ret)

        return Str.whitespaces(ret, no_empty=True)
    
    @staticmethod
    def case_snake(data: str, /,) -> str:
        return '_'.join(Str.case_prepare(data)).lower()

    @staticmethod
    def case_studly(data: str) -> str:
        return ''.join([str(part).title() for part in Str.case_prepare(data)])
    
    @staticmethod
    def case_camel(data: str) -> str:
        ret = []

        for idx, val in enumerate(Str.case_prepare(data)):
            if idx == 0:
                ret.append(val.lower())
            else:
                ret.append(val.title())

        return ''.join(ret)

### END: Cases