### BEGIN: Imports
from operator import is_
import typing as t
import re, pydash
from ansible_collections.aybarsm.all.plugins.module_utils._app.constants import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils.support.utils import Utils
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import (
    ModeMatch, ModeResult
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class StrMatches(t.TypedDict, total=False):
    is_cli: bool
    is_all: bool
    is_prepare: bool
    is_escape_data: bool
    is_escape_pattern: bool
    is_first: bool

class Str:
### BEGIN: Locate
    @staticmethod
    def find(data: str, needle: str, reverse: bool = False, before: bool = True, **kwargs) -> str:
        default = str(kwargs.pop('default', Sentinel.UNSET))

        index = data.rfind(needle) if reverse else data.find(needle)
        ret = str(data if index == -1 else (data[:index] if before else data[index + len(needle):]))
        return default if default != Sentinel.UNSET and ret == data else ret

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
        data: str | t.Sequence[str], 
        patterns: str | t.Sequence[str], 
        /,
        # cli: bool = False,
        match: str | ModeMatch = ModeMatch.ANY,
        result: str | ModeResult = ModeResult.ALL,
        prepare: bool = False,
        escape_data: bool = False,
        escape_pattern: bool = False,
        **kwargs
    ) -> list[str] | str:
        match = ModeMatch.make(match)
        result = ModeResult.make(result)

        if isinstance(patterns, str):
            patterns = [patterns]
        
        if len(patterns) == 0:
            return []
        
        # if cli:
        #     patterns = pydash.flat_map(
        #         patterns, 
        #         lambda entry: App.Convert.From.cli(entry, iterable=True, stripped=True)
        #     )
        
        if isinstance(data, str):
            data = [data]
        
        if not isinstance(data, list):
            data = list(data)
        
        ret = []

        for idx, entry in enumerate(data):
            if escape_data:
                entry = re.escape(entry)
            
            for pattern in patterns:
                if escape_pattern:
                    pattern = re.escape(pattern)
                
                if prepare:
                    pattern = Str.wrap(pattern, '^', '$')
                
                res = match.early(re.match(rf"{pattern}", entry) != None)
                if res != None:
                    break
            
            if result.is_('first') and len(ret) > 0:
                break
        
        if result.is_('first') and len(ret) > 0:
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
    def pad(data: t.Any, count: int = 4, char: str = ' ', **kwargs)-> str:
        padding = kwargs.pop('pad')
        if padding not in ['left', 'right', 'both']:
            raise ValueError(f'Invalid padding type [{padding}]. Available: left, right, both')

        count = max([count, 0])
        data = str(Utils.to_text(data))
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
    def lines(data: t.Optional[str], no_empty: bool = False) -> list[str]:
        if data == None or data.strip() == '':
            return []
        
        ret = data.splitlines()
        
        if no_empty:
            ret = [line for line in ret if re.sub(r'\s+', ' ', str(line).strip()).strip() != '']

        return ret
### END: Manipulate

### BEGIN: Factory
    @staticmethod
    def repeat(data: str, times: int = 1, as_list: bool = False) -> list[str]|str:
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
### END: Cases