### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, asyncio, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.callable import CallableSignature
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Caller:
    class Config(t.TypedDict, total=False):
        self_: t.NotRequired[object]
        context_: t.NotRequired[t.Any]
        with_: t.NotRequired[t.Sequence[t.Any]]
        args: t.NotRequired[t.Sequence[t.Any]]
        kwargs: t.NotRequired[t.Mapping[str, t.Any]]
        globalns: t.NotRequired[dict[str, t.Any]]
        localns: t.NotRequired[dict[str, t.Any]]
        include_extras: t.NotRequired[bool]

    @staticmethod
    def is_config_empty(conf: Config = {}, /) -> bool:
        for key_ in ['self_', 'context_', 'with_', 'args', 'kwargs']:
            val_ = conf.get(key_, App.Sentinel.UNSET)
            if App.filled(val_):
                return False
        
        return True
    
    @staticmethod
    def debug(callback: t.Callable, conf: Config = {}, /) -> dict[str, t.Any]:
        args, kwargs = Caller.prepare(callback, conf)
        return {
            'sig': Caller.signature(callback, conf),
            'with_': Caller.resolve_with(conf),
            'args': args,
            'kwargs': kwargs,
        }
    
    @staticmethod
    def resolve_with(conf: Config = {}, /) -> dict[type, t.Any]:
        ret = {}
        for item in list(conf.get('with_', [])):
            App.raise_if(
                isinstance(item, type),
                f'with_ item [{App.to_text(item)}] cannot be a type for caller.'
            )
            
            type_ = type(item)

            if type_ not in ret:
                ret[type_] = []
            
            ret[type_].append(item)
        
        if 'self_' in conf and conf['self_'] != App.Sentinel.UNSET:
            App.raise_if(
                isinstance(conf['self_'], type),
                f'self_ item [{App.to_text(conf['self_'])}] cannot be a type for caller.'
            )

            type_ = type(conf['self_'])
            if type_ not in ret:
                ret[type_] = []
            
            ret[type_].insert(0, conf['self_'])
        
        return ret
    
    @staticmethod
    def resolve_bound(name: str, sig: CallableSignature, with_: dict[type, t.Any], /) -> t.Any:
        ret = App.Sentinel.UNSET
        key_ = App.Sentinel.UNSET

        hints = [hint for hint in sig.hints.get(name, []) if not App.Validate.Data.python_native(hint)]
        for hint in hints:
            if hint in with_:
                key_ = hint
            else:
                for type_ in with_.keys():
                    if hint in type_.__mro__:
                        key_ = type_
                        break
        
        if key_ != App.Sentinel.UNSET:
            ret = with_[type_].pop()
            if len(with_[type_]) == 0:
                del with_[type_]
            
        return ret
    
    @staticmethod
    def signature(callback: t.Callable, conf: Config = {}, /) -> CallableSignature:
        sig_kwargs = {}
        
        for kwarg in ['globalns', 'localns', 'include_extras']:
            if kwarg in conf:
                sig_kwargs[kwarg] = conf[kwarg]
        
        return CallableSignature.make(callback, **sig_kwargs)
    
    @staticmethod
    def prepare(
        callback: t.Callable, 
        conf: Config = {}, /
    ) -> tuple[list[t.Any], dict[str, t.Any]]:
        if Caller.is_config_empty(conf):
            return ([], {})
        
        args = list(conf.get('args', []))
        kwargs = dict(conf.get('kwargs', {}))
        with_ = Caller.resolve_with(conf)
        
        if 'context_' in conf and conf['context_'] != App.Sentinel.UNSET and not 'context' in kwargs:
            kwargs['context'] = conf['context_']

        sig = Caller.signature(callback, conf)
        send_args: list[t.Any] = []
        send_kwargs: dict[str, t.Any] = {}
        params_pos = sig.params(['pos', 'any'])
        count_pos = len(params_pos.keys())

        for name, param in sig.parameters.items():
            bound = Caller.resolve_bound(name, sig, with_)

            if bound != App.Sentinel.UNSET:
                if param.kind.is_('key'):
                    send_kwargs[name] = bound
                else:
                    send_args.insert(param.pos, bound)
            elif param.kind.is_('key') and name in kwargs:
                send_kwargs[name] = kwargs.pop(name)
            elif param.kind.is_('pos', 'any') and len(send_args) < count_pos and len(args) > 0:
                send_args.insert(param.pos, args.pop())
            elif param.kind.is_('args'):
                if len(args) > 0:
                    send_args.extend(args)
                args = []
            elif param.kind.is_('kwargs'):
                for key_ in kwargs.keys():
                    if key_ not in send_kwargs:
                        send_kwargs[key_] = kwargs[key_]
                    
                kwargs = {}
        
        ret = [send_args, send_kwargs]
        return tuple(ret)
        
    @staticmethod
    def call(callback: t.Callable, conf: Config = {}, /) -> t.Any:
        send_args, send_kwargs = Caller.prepare(callback, conf)
        return callback(*send_args, **send_kwargs)
    
    @staticmethod
    async def call_async(callback: t.Callable, conf: Config = {}, /) -> t.Any:
        return await Caller.call(callback, conf)
    
    @staticmethod
    async def call_semaphore(semaphore: asyncio.Semaphore, callback: t.Callable, conf: Config = {}, /) -> t.Any:
        async with semaphore:
            if asyncio.iscoroutinefunction(callback):
                result = await Caller.call(callback, conf)
            else:
                result = await asyncio.get_running_loop().run_in_executor(None, lambda: Caller.call(callback, conf))
        
            return result