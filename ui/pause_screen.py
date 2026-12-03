
class PauseScreenUI:

    def draw_pause_menu(self, width, height):
        cx = width / 2
        cy = height / 2

        self.draw_panel(
            cx - 220, cy - 245,
            cx + 220, cy + 245
        )

        self.draw_text(
            cx, cy - 185,
            "GAME PAUSED",
            23, bold=True
        )

        options = [
            ("RESUME", self.resume_game),
            ("RESTART", self.restart_game),
            ("SETTINGS", lambda: self.open_submenu("settings")),
            ("CONTROLS", lambda: self.open_submenu("controls")),
            ("AI ANALYTICS", lambda: self.open_submenu("analytics")),
            ("MAIN MENU", self.main_menu)
        ]

        for index, (label, action) in enumerate(options):
            self.add_button(
                cx - 145,
                cy - 140 + index * 57,
                290, 44,
                label, action
            )
