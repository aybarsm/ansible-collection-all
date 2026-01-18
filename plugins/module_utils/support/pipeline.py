### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, te, dt, 
    ENUMERATABLE, 
    App, 
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support.model import Model
from ansible_collections.aybarsm.utils.plugins.module_utils.support._model.misc import IdMixin
from ansible_collections.aybarsm.utils.plugins.module_utils.support._model.status import StatusMixin, Status
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Pipeline(Model, IdMixin, StatusMixin):
    context: t.Any = dt.field(init=True, default=App.Sentinel.UNSET)
    last: t.Any = dt.field(init=False, default=App.Sentinel.UNSET, metadata={'protected': True})
    
    def trough(self, callbacks: t.Sequence[t.Callable]) -> te.Self:
        self._set_status(Status.RUNNING)

        for idx, callback in enumerate(callbacks):
            self.last = App.Caller.call(callback, {'self_': self, 'kwargs': {'pipe_stage': idx, 'pipeline': self}})
            
            if self.last == App.Sentinel.ABORT:
                self.abort()
            
            if self.status.aborted():
                break

            self.context = App.to_copied(self.last)
        
        if not self.status.aborted():
            self._set_status(Status.COMPLETED)

        return self
    
    def then(self, callback: t.Callable, *args, **kwargs) -> t.Any:
        kwargs = dict(kwargs)
        kwargs['pipe_callback'] = callback
        kwargs['pipe_stage'] = 'final'
        kwargs['pipeline'] = self

        return App.Caller.call(callback, {'self_': self, 'args': args, 'kwargs': kwargs})

    def thenReturn(self) -> t.Any:
        return self.context
    
    def thenLast(self) -> t.Any:
        return self.last
    
    def abort(self) -> te.Self:
        if not self.status.abortable():
            raise RuntimeError('Only running pipe can be aborted.')
        
        self._set_status(Status.ABORTED)

        return self
    
    @staticmethod
    def send(context: t.Any) -> "Pipeline":
        return Pipeline(context=context)