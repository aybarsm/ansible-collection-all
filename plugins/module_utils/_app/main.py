### BEGIN: Imports
import typing as t
import re, importlib, os, abc
from ansible_collections.aybarsm.all.plugins.module_utils.support.container import MutableContainer
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class AppMeta(MutableContainer):
    pass

class App(MutableContainer):
    meta: AppMeta
    
    def __init__(self, container: dict[str, t.Any] = {}, /, meta: dict[t.Any, t.Any] = {}):
        super().__init__(container)
        
        if not 'cache' in meta:
            meta['cache'] = {}
        
        self.meta = AppMeta(meta)
        
        post_init = getattr(self, '_post_init', None)
        if callable(post_init):
            post_init()
        
    # BEGIN: Properties
    @property
    def cache(self) -> dict[t.Any, t.Any]:
        if not 'cache' in self.meta:
            self.meta['cache'] = {}
        
        return self.meta['cache']
    # END: Properties
    
    # BEGIN: Custom Implementations
    @staticmethod
    def value(data: t.Any) -> t.Any:
        return data() if callable(data) else data
    
    def resolve(self, fqn: str, /, pipe: t.Optional[t.Callable[[t.Any], t.Any]] = None) -> t.Any:
        fqn = re.sub(r'\.+', '.', fqn).strip('.')

        if fqn in self:
            return self[fqn]

        self.env_set('ANSIBLE_DEPRECATION_WARNINGS', 'False', 'True')
        segments = fqn.split('.')
        path = '.'.join(segments[:-1])
        try:
            module = importlib.import_module(path)
        except Exception as e:
            raise ValueError(f'Module not found in [{path}] path: {str(e)}')
        finally:
            self.env_restore('ANSIBLE_DEPRECATION_WARNINGS')

        target = segments[-1]
        if not hasattr(module, target):
            raise ValueError(f'Import target [{target}] not found in [{path}] path module')

        target = getattr(module, target)

        if callable(pipe):
            target = pipe(target)

        self[fqn] = target

        return self[fqn]
    
    def env_set(self, key: str, value: t.Any, default: t.Any) -> None:
        if not f'env.{key}' in self.cache:
            self.cache[f'env.{key}'] = os.environ.get(key, default)

        os.environ[key] = value

    def env_restore(self, key: str) -> None:
        if f'env.{key}' in self.cache:
            os.environ[key] = self.cache[f'env.{key}']
    # END: Custom Implementations

    # BEGIN: Third Party
    @property
    def Pydash(self):
        if not self.has('third.pydash'):
            import pydash
            self.data['third.pydash'] = pydash
        
        return self.data['third.pydash']

    @property
    def Rich(self):
        if not self.has('third.rich'):
            import rich
            self.data['third.rich'] = rich
        
        return self.data['third.rich']
    
    @property
    def RichConsole(self):
        if not self.has('third.rich_console'):
            import rich.console
            self.data['third.rich_console'] = rich.console
        
        return self.data['third.rich_console']

    @property
    def RichPretty(self):
        if not self.has('rich_pretty'):
            import rich.pretty
            self.data['rich_pretty'] = rich.pretty
        
        return self.data['rich_pretty']

    @property
    def Xxhash(self):
        if not self.has('xxhash'):
            import xxhash
            self.data['xxhash'] = xxhash
        
        return self.data['xxhash']
    # END: Third Party