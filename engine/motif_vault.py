"""Motif Vault: cross-project DNA transplant and mashup library."""


class MotifVault:
    def __init__(self):
        self.items = {}

    def save_hook(self, name, hook):
        self.items[name] = hook

    def import_mashup(self, name):
        if name not in self.items:
            raise KeyError(name)
        return self.items[name]

    def list(self):
        return list(self.items.keys())
