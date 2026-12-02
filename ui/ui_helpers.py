
class UIHelpers:

    def handle_click(self, event):
        for bounds, action in reversed(self.buttons):
            x1, y1, x2, y2 = bounds

            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                action()
                return

    def add_button(
        self, x, y, width, height, label, action,
        fill="#182b40", outline="#4d8cae"
    ):
        self.canvas.create_rectangle(
            x, y, x + width, y + height,
            fill=fill,
            outline=outline,
            width=2,
            tags="ui"
        )

        self.canvas.create_text(
            x + width / 2,
            y + height / 2,
            text=label,
            fill="#e7f4ff",
            font=("Consolas", 11, "bold"),
            tags="ui"
        )

        self.buttons.append(
            ((x, y, x + width, y + height), action)
        )

    def draw_text(
        self, x, y, value, size=11,
        color="#e7f4ff", anchor="center", bold=False
    ):
        self.canvas.create_text(
            x, y,
            text=value,
            anchor=anchor,
            fill=color,
            font=(
                "Consolas",
                size,
                "bold" if bold else "normal"
            ),
            tags="ui"
        )

    def draw_panel(self, x1, y1, x2, y2):
        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            fill="#101b2a",
            outline="#426582",
            width=1,
            tags="ui"
        )
