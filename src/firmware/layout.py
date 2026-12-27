LAYOUTS = {
    'music': {'title': 12, 'time': 44},
    'status': {'name': 0, 'value': 24},
}


class Layout:
    def __init__(self, display):
        self.display = display
        self.select('music')

    def select(self, name):
        if name not in LAYOUTS:
            return False
        self.rows = LAYOUTS[name]
        self.values = {slot: '' for slot in self.rows}
        self.draw()
        return True

    def update(self, slot, value):
        if slot not in self.values:
            return False
        self.values[slot] = value[:16]
        self.draw()
        return True

    def draw(self):
        self.display.fill(0)
        for slot, y in self.rows.items():
            self.display.text(self.values[slot], 0, y, 1)
        self.display.show()