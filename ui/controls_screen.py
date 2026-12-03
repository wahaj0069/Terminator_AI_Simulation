
class ControlsScreenUI:

    def draw_controls(self, width, height):
        cx = width / 2
        cy = height / 2

        self.draw_panel(
            cx - 270, cy - 215,
            cx + 270, cy + 215
        )

        self.draw_text(
            cx, cy - 165,
            "CONTROLS",
            23, bold=True
        )

        lines = [
            "W / UP       Move North",
            "S / DOWN     Move South",
            "A / LEFT     Move West",
            "D / RIGHT    Move East",
            "W + D        Move Diagonally",
            "MOVE         Uses Energy",
            "CYAN ORBS    Restore Energy",
            "SARAH        Automatic Energy Shield",
            "SHIELD       3s Active / 9s Recharge",
            "M / SPACE    Pause Menu",
            "R            Restart",
            "F11          Fullscreen",
            "ESC          Menu / Back"
        ]

        for index, line in enumerate(lines):
            self.draw_text(
                cx,
                cy - 135 + index * 21,
                line,
                10
            )

        self.add_button(
            cx - 145,
            cy + 150,
            290, 43,
            "BACK",
            self.back_from_submenu
        )
