### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   t, dt, enum, inspect, 
   ENUMERATABLE, MappingImmutable, NonNegativeInt, WhenCallback,
   App,
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.callable import CallableParameterKind
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

CallableSignatureParameters = MappingImmutable[str, "CallableParameter"]
CallableSignatureHints = MappingImmutable[str, tuple[type, ...]]

class CallableContext(t.TypedDict):
    args: ENUMERATABLE[t.Any]
    kwargs: t.Mapping[t.Any, t.Any]

@t.final
@dt.dataclass(init=True, frozen=True)
class CallableParameter:
    raw: inspect.Parameter = dt.field(init=True)
    pos: NonNegativeInt = dt.field(init=True)
    kind: CallableParameterKind = dt.field(init=False)

    def __post_init__(self):
        object.__setattr__(self, 'kind', CallableParameterKind.make(self.raw.kind))
    
    @property
    def parameter(self) -> inspect.Parameter:
        return self.raw
    
    @property
    def param(self) -> inspect.Parameter:
        return self.raw

    @property
    def types(self) -> set[type]:
        ret = set()

        if not self.has('annotation'):
            return ret
        
        origin = t.get_origin(self.raw.annotation)
        
        return ret
    
    def has(self, *of: str, **kwargs) -> bool:
        kwargs = dict(kwargs)
        kwargs['unset'] = kwargs.get('unset', []) + [inspect.Parameter.empty, inspect._empty]

        return App.Validate.Data.attr(self.raw, *of, **kwargs)

@t.final
@dt.dataclass(init=True, frozen=True)
class CallableSignature:
    raw: inspect.Signature = dt.field(init=True)
    hints: CallableSignatureHints = dt.field(init=True)
    name_: t.Optional[str] = dt.field(init=True, default=None)
    parameters: CallableSignatureParameters = dt.field(init=False)
    
    def __post_init__(self):
        params = {}
        for pos, name in enumerate(self.raw.parameters.keys()):
            params[name] = CallableParameter(self.raw.parameters[name], pos)
        
        params = dict(sorted(params.items(), key=lambda item: item[1].pos))
        
        object.__setattr__(self, 'parameters', MappingImmutable(params))
    
    @property
    def signature(self) -> inspect.Signature:
        return self.raw
    
    @property
    def sig(self) -> inspect.Signature:
        return self.signature
    
    @property
    def name(self) -> str | object:
        return self.signature if self.signature else App.Sentinel.UNSET

    def params(
        self, 
        kinds: str | CallableParameterKind | ENUMERATABLE[str | CallableParameterKind] = [],
        attr: str | ENUMERATABLE[str] = [],
        filter_: t.Optional[WhenCallback] = None,
    ) -> CallableSignatureParameters:
        ret = MappingImmutable(self.parameters.copy())
        only = set([CallableParameterKind.make(_) for _ in set(App.Convert.To.enumeratable(kinds))])
        attr = App.Convert.To.enumeratable(attr)
        has_filters = len(only) > 0 or len(attr) > 0 or filter_

        if not has_filters:
            return ret
        
        keys_ = list(ret.keys())
        ret = dict(ret)
        
        for key_ in keys_:
            is_filtered = len(only) > 0 and ret[key_].kind not in only
            is_filtered = is_filtered or (len(attr) > 0 and ret[key_].has(*attr))
            is_filtered = is_filtered or (filter_ and not App.Caller.call(filter_, {'self_': self, 'args':[ret[key_], key_]}))
            
            if is_filtered:
                del ret[key_]
                            
        return MappingImmutable(ret)
    
    def param_count(
        self, 
        kinds: str | CallableParameterKind | ENUMERATABLE[str | CallableParameterKind] = [],
        attr: str | ENUMERATABLE[str] = [],
        filter_: t.Optional[WhenCallback] = None,
    ) -> int:
        return len(self.params(kinds, attr, filter_).keys())

    @staticmethod
    def make(
        data: t.Callable,
        /,
        globalns: t.Optional[dict[str, t.Any]] = None,
        localns: t.Optional[dict[str, t.Any]] = None,
        include_extras: bool = False,
    ) -> "CallableSignature":
        raw = inspect.signature(data)
        name_ = data.__name__
        hints = {}
        
        hint_kwargs = {
            'include_extras': include_extras,
            'globalns': {},
            'localns': localns,
        }

        if globalns:
            hint_kwargs['globalns'] = data.__globals__
            for key_, val_ in globalns.items():
                hint_kwargs['globalns'][key_] = val_
        
        for kwarg in ['globalns', 'localns']:
            if App.blank(hint_kwargs[kwarg]):
                del hint_kwargs[kwarg]
        
        for name, hint in t.get_type_hints(data, **hint_kwargs).items():
            args = t.get_args(hint)
            if len(args) > 0:
                hints[name] = []
                for arg in args:
                    if not isinstance(arg, type) and t.get_origin(arg):
                        arg = t.get_origin(arg)
                    hints[name].append(arg)
            elif isinstance(t.get_origin(hint), type):
                hints[name] = [t.get_origin(hint)]
            elif isinstance(hint, type):
                hints[name] = [hint]
            else:
                hints[name] = []
            
            hints[name] = tuple(hints[name])
        
        return CallableSignature(raw, CallableSignatureHints(hints), name_)