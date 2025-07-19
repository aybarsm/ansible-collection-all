from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import data as dot

class TestModule(object):
    def tests(self):
        return {
            'contains': dot.contains,
            'has': dot.has,
        }