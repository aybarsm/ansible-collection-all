### BEGIN: Imports
import typing as t
import re
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    sentinel, filled,
)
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
        return Str.find(data, needle, **kwargs)

    @staticmethod
    def before_last(data: str, needle: str, **kwargs)-> str:
        return Str.find(data, needle, reverse = True, **kwargs)

    @staticmethod
    def after(data: str, needle: str, **kwargs)-> str:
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
        
        patterns = Convert.to_list(patterns)
        
        if len(patterns) == 0:
            return []
        
        if cli_:
            patterns = Data.pydash().flat_map(
                patterns, 
                lambda entry: Convert.from_cli(entry, **from_cli_kwargs_)
            )
        
        data = Convert.to_list(data)
        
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

### END: Manipulate

### BEGIN: Factory
    @staticmethod
    def repeat(data: str, times: int = 1, as_list: bool = False) -> t.Union[str, list[str]]:
        ret = [data for _ in range(max(times, 1))]
        return ret if as_list else ''.join(ret)
### END: Factory

### BEGIN: Cases
    @staticmethod
    def case_snake(data: str) -> str:
        ret = data.replace('-', ' ')
        ret = re.sub(r'([A-Z]+)', r' \1', ret)
        ret = re.sub(r'([A-Z][a-z]+)', r' \1', ret)
        return '_'.join(ret.split()).lower()

    @staticmethod
    def case_studly(data: str) -> str:
        data = Str.case_snake(data)
        ret = []
        for part in data.split('_'):
            if part.strip() == '':
                continue

            ret.append(str(part).capitalize())
        
        return ''.join(ret)

### END: Cases