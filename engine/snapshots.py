"""A/B/C/D Snapshot Store: serialize/deserialize complete blueprint states."""


class SnapshotStore:
    def __init__(self, capacity=4):
        self.capacity = capacity
        self.slots = {}

    def save(self, slot, state):
        if slot not in ("A", "B", "C", "D"):
            raise ValueError("slot must be A/B/C/D")
        if len(self.slots) >= self.capacity and slot not in self.slots:
            raise ValueError("snapshot store full")
        self.slots[slot] = state

    def load(self, slot):
        if slot not in self.slots:
            raise KeyError("no snapshot for slot %s" % slot)
        return self.slots[slot]

    def save_a(self, state): return self.save("A", state)
    def save_b(self, state): return self.save("B", state)
    def save_c(self, state): return self.save("C", state)
    def save_d(self, state): return self.save("D", state)
    def load_a(self): return self.load("A")
    def load_b(self): return self.load("B")
    def load_c(self): return self.load("C")
    def load_d(self): return self.load("D")
