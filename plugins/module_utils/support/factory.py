### BEGIN: Imports
from jinja2.runtime import Context as JinjaContext
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, dt, re, datetime, 
    ENUMERATABLE, PositiveInt, 
    App,
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support._model.misc import FormatDateTime
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Factory:
    @staticmethod
    def ts(
        format: str | FormatDateTime = FormatDateTime.RAW, 
        data: t.Optional[datetime.datetime] = None
    ) -> datetime.datetime | int | str:
        data = data or datetime.datetime.now(datetime.timezone.utc)
        return FormatDateTime.make(format).format(data)

    @staticmethod
    def timestamp(**kwargs):
        return Factory.ts(**kwargs)
    
    class Rand:
        @staticmethod
        def str_(length: PositiveInt = 32)-> str:
            import random, string
            return ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(length))
        
        @staticmethod
        def string(length: PositiveInt = 32)-> str:
            return Factory.Rand.str_(length)
    
    class Fs:
        class Path:
            @staticmethod
            def tmp(final: str, is_dir: bool, *parents: str, **kwargs) -> str:
                import tempfile
                
                ensure_exists = kwargs.pop('ensure_exists', False) == True
                ret = App.Convert.To.Fs.Path.joined(*([tempfile.gettempdir()] + list(parents) + [final]))
                
                if ensure_exists:
                    App.Utils.Fs.Path.ensure_exists(ret, is_dir)
                
                return ret
    
    class Play:
        @staticmethod
        def meta(vars: t.Mapping, **kwargs) -> dict:
            defaults = kwargs.pop('defaults', {})
            cache_make = kwargs.pop('cache_make', False)

            hash_ = App.Sentinel.play_hash(vars)
            ret = {
                'hash': hash_,
                'ts': {
                    'raw': App.Sentinel.ts,
                    'str': Factory.ts(FormatDateTime.STR, App.Sentinel.ts),
                    'safe': Factory.ts(FormatDateTime.SAFE, App.Sentinel.ts),
                    'long': Factory.ts(FormatDateTime.LONG, App.Sentinel.ts),
                    'long_safe': Factory.ts(FormatDateTime.LONG_SAFE, App.Sentinel.ts),
                    'timestamp': Factory.ts(FormatDateTime.TIMESTAMP, App.Sentinel.ts),
                },
                'cache_file': Factory.Fs.Path.tmp(f'play_{hash_}.json', False),
            }

            if cache_make:
                defaults['play'] = ret
                App.Utils.Fs.Save.json(defaults, ret['cache_file'])

            return ret
        
    class Net:
        @staticmethod
        def random_mac(value: str, seed=None):
            value = value.lower()
            mac_items = value.split(':')

            if len(mac_items) > 5:
                raise ValueError(f'Invalid value ({value}) for random_mac: 5 colon(:) separated items max')

            err = ""
            for mac in mac_items:
                if not mac:
                    err += ",empty item"
                    continue
                if not re.match('[a-f0-9]{2}', mac):
                    err += f",{mac} not hexa byte"
            err = err.strip(',')

            if err:
                raise ValueError(f'Invalid value ({value}) for random_mac: {err}')

            from random import Random, SystemRandom
            if seed is None:
                r = SystemRandom()
            else:
                r = Random(seed)
            
            v = r.randint(68719476736, 1099511627775)
            remain = 2 * (6 - len(mac_items))
            rnd = f'{v:x}'[:remain]
            return value + re.sub(r'(..)', r':\1', rnd)
        
    class Jinja:
        @staticmethod
        def globalns() -> dict[str, t.Any]:
            return {
                'Context': App.resolve('jinja2.runtime.Context'),
                'Environment': App.resolve('jinja2.environment.Environment'),
                'EvalContext': App.resolve('jinja2.nodes.EvalContext'),
            }

        @staticmethod
        def with_(context: t.Optional[JinjaContext]) -> list[t.Any]:
            if not context:
                return []
            
            return [
                context,
                context.environment,
                context.eval_ctx
            ]