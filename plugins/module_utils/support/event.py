### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import t
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

EventChannel = str
EventPayload = t.Any
EventHandleCallback = t.Callable[[EventChannel, EventPayload], None]

@t.final
class Event:
   __listeners: dict[EventChannel, list[EventHandleCallback]] = {}

   @classmethod
   def dispatch(cls, event: EventChannel, payload: EventPayload) -> None:
      if event not in cls.__listeners:
         return
      
      for callback in cls.__listeners[event]:
         callback(event, payload)
   
   @classmethod
   def listen(cls, event: EventChannel, callback: EventHandleCallback) -> None:
      if event not in cls.__listeners:
         cls.__listeners[event] = []
      
      cls.__listeners[event].append(callback)
