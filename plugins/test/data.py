from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.common import data as dot

class TestModule(object):
    def tests(self):
        return {
            'contains': dot.contains,
            'has': dot.has,
        }