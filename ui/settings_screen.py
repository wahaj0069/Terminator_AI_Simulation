
class SettingsScreenUI:

    def change_speed(self, amount):
        self.engine.set_speed(
            self.engine.speed_multiplier + amount
        )

    def draw_settings(self, width, height):
        cx = width / 2
        cy = height / 2

        self.draw_panel(
            cx - 240, cy - 200,
            cx + 240, cy + 200
        )

        self.draw_text(
            cx, cy - 145,
            "SETTINGS",
            23, bold=True
        )

        self.draw_text(
            cx, cy - 85,
            f"Simulation Speed: {self.engine.speed_multiplier:.1f}x",
            14
        )

        self.add_button(
            cx - 145, cy - 40,
            135, 43,
            "SLOWER",
            lambda: self.change_speed(-0.5)
        )

        self.add_button(
            cx + 10, cy - 40,
            135, 43,
            "FASTER",
            lambda: self.change_speed(0.5)
        )

        self.add_button(
            cx - 145, cy + 30,
            290, 43,
            "FULLSCREEN",
            self.toggle_fullscreen
        )

        self.add_button(
            cx - 145, cy + 100,
            290, 43,
            "BACK",
            self.back_from_submenu
        )
