from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import validate

class TestModule(object):
    def tests(self):
        return {
            'str_starts': validate.strStartsWith,
            'str_ends': validate.strEndsWith,
            'str_regex': validate.strIsRegex,
            'str_contains': validate.strContains,
        }