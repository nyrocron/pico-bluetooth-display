def grid(*bands):
    cells = {}
    top = 0
    for bottom, scale, slots in bands:
        for i, slot in enumerate(slots):
            left = i * 128 // len(slots)
            right = (i + 1) * 128 // len(slots)
            cells[slot] = (left, top, right - left, bottom - top, scale)
        top = bottom
    return cells


LAYOUTS = {
    '12': grid((40, 3, 'a'), (64, 1, 'bc')),
    '11': grid((32, 2, 'a'), (64, 2, 'b')),
    '22': grid((32, 2, 'ab'), (64, 1, 'cd')),
    '33': grid((32, 1, 'abc'), (64, 1, 'def')),
    '1': grid((64, 4, 'a')),
    '21': grid((32, 1, 'ab'), (64, 2, 'c')),
    '32': grid((32, 1, 'abc'), (64, 1, 'de')),
}


def draw_value(display, value, x, y, scale):
    display.text(value, x, y, 1)
    if scale == 1 or not value:
        return
    # Expand in place from the far corner so unread source pixels survive.
    for dy in range(7, -1, -1):
        for dx in range(len(value) * 8 - 1, -1, -1):
            color = display.pixel(x + dx, y + dy)
            display.fill_rect(x + dx * scale, y + dy * scale, scale, scale, color)


class Layout:
    def __init__(self, display):
        self.display = display
        self.select('12')

    def select(self, name):
        if name not in LAYOUTS:
            return False
        self.rows = LAYOUTS[name]
        self.values = {slot: '' for slot in self.rows}
        self.labels = {slot: slot.upper() for slot in self.rows}
        self.draw()
        return True

    def update(self, slot, value, label=False):
        if slot not in self.values:
            return False
        fields = self.labels if label else self.values
        fields[slot] = value[:16]
        self.draw()
        return True

    def draw(self):
        self.display.fill(0)
        for slot, (x, y, width, height, scale) in self.rows.items():
            if x:
                self.display.vline(x, y, height, 1)
            if y:
                self.display.hline(x, y, width, 1)
            self.display.text(self.labels[slot][: (width - 2) // 8], x + 2, y + 2, 1)
            value = self.values[slot][: (width - 2) // (8 * scale)]
            left = x + (width - len(value) * 8 * scale) // 2
            top = y + 10 + (height - 10 - 8 * scale) // 2
            draw_value(self.display, value, left, top, scale)
        self.display.show()