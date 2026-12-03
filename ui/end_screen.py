
class EndScreenUI:

    def draw_end_screen(self, width, height):
        cx = width / 2
        cy = height / 2

        self.draw_panel(
            cx - 265, cy - 175,
            cx + 265, cy + 175
        )

        self.draw_text(
            cx, cy - 115,
            (self.engine.result or "COMPLETE").upper(),
            21, "#ffd166",
            bold=True
        )

        self.draw_text(
            cx, cy - 60,
            f"Survival Time: {self.engine.simulation_time:.1f}s",
            14
        )

        self.draw_text(
            cx, cy - 30,
            f"Energy Orbs Collected: {self.engine.energy_orbs.total_collected}",
            11, "#62e9ff"
        )

        self.add_button(
            cx - 145, cy + 10,
            290, 44,
            "RESTART",
            self.restart_game
        )

        self.add_button(
            cx - 145, cy + 75,
            290, 44,
            "MAIN MENU",
            self.main_menu
        )
