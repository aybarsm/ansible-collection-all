### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   enum, datetime, 
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.enum import BaseEnum
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FormatDateTime(BaseEnum["FormatDateTime"], enum.StrEnum):
    RAW = enum.auto()
    TIMESTAMP = enum.auto()
    TS = TIMESTAMP
    STRING = enum.auto()
    STR = STRING
    ISO8601 = STRING
    LONG = enum.auto()
    SAFE = enum.auto()
    LONG_SAFE = enum.auto()
    ASN1 = enum.auto()

    def format(self, data: datetime.datetime) -> datetime.datetime | int | str:
        match self:
            case self.RAW:
                return data
            case self.STRING:
                return str(data.strftime("%Y-%m-%dT%H:%M:%SZ"))
            case self.LONG:
                return str(data.strftime("%Y-%m-%dT%H:%M:%S") + f".{data.microsecond * 1000:09d}Z")
            case self.SAFE:
                return str(data.strftime("%Y%m%dT%H%M%SZ"))
            case self.LONG_SAFE:
                return str(data.strftime("%Y%m%dT%H%M%S") + f".{data.microsecond * 1000:09d}Z")
            case self.TIMESTAMP:
                return int(data.timestamp())
            case self.ASN1:
                return str(data.strftime('%Y%m%d%H%M%SZ'))