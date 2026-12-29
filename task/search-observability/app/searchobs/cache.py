"""Result cache for searchobs-v0."""
from collections import OrderedDict


class ResultCache:
    def __init__(self, max_entries=512):
        self.max_entries = max_entries
        self._store = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key):
        if key in self._store:
            self._store.move_to_end(key)
            self.hits += 1
            return self._store[key]
        self.misses += 1
        return None

    def put(self, key, value):
        self._store[key] = value
        self._store.move_to_end(key)
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    def clear(self):
        self._store.clear()
