
import math


class HealthZoneUI:

    def draw_health_zone(self):
        recovery = getattr(
            self.engine,
            "health_recovery",
            None
        )

        if recovery is None:
            return

        position = recovery.get_hospital_position()

        if position is None:
            return

        row, col = position

        world_x, world_y = self.engine.grid_center(
            row,
            col
        )

        x, y = self.world_to_screen(
            world_x,
            world_y
        )

        scale = self.world_scale

        pulse = (
            math.sin(self.animation_time * 3.5) + 1
        ) / 2

        outer_radius = (23 + pulse * 5) * scale
        inner_radius = 16 * scale

        self.canvas.create_oval(
            x - outer_radius,
            y - outer_radius,
            x + outer_radius,
            y + outer_radius,
            fill="#145c3d",
            outline="",
            stipple="gray25",
            tags="dynamic"
        )

        self.canvas.create_oval(
            x - 20 * scale,
            y - 20 * scale,
            x + 20 * scale,
            y + 20 * scale,
            fill="#103e2b",
            outline="#36e98c",
            width=max(1, 2 * scale),
            tags="dynamic"
        )

        self.canvas.create_oval(
            x - inner_radius,
            y - inner_radius,
            x + inner_radius,
            y + inner_radius,
            fill="#196a44",
            outline="#8cffb7",
            width=max(1, scale),
            tags="dynamic"
        )

        cross_width = 4.5 * scale
        cross_length = 11 * scale

        self.canvas.create_rectangle(
            x - cross_width,
            y - cross_length,
            x + cross_width,
            y + cross_length,
            fill="#f1fff5",
            outline="",
            tags="dynamic"
        )

        self.canvas.create_rectangle(
            x - cross_length,
            y - cross_width,
            x + cross_length,
            y + cross_width,
            fill="#f1fff5",
            outline="",
            tags="dynamic"
        )

        self.canvas.create_text(
            x,
            y - 31 * scale,
            text="MEDICAL",
            fill="#91ffc0",
            font=(
                "Consolas",
                max(8, int(9 * scale)),
                "bold"
            ),
            tags="dynamic"
        )

        if recovery.healing:
            progress = recovery.get_statistics()[
                "healing_progress"
            ]

            bar_width = 46 * scale
            bar_y = y + 27 * scale

            self.canvas.create_rectangle(
                x - bar_width / 2,
                bar_y,
                x + bar_width / 2,
                bar_y + 6 * scale,
                fill="#173426",
                outline="#93ffc0",
                tags="dynamic"
            )

            self.canvas.create_rectangle(
                x - bar_width / 2,
                bar_y,
                x - bar_width / 2
                + bar_width * progress / 100,
                bar_y + 6 * scale,
                fill="#5aff91",
                outline="",
                tags="dynamic"
            )

            self.canvas.create_text(
                x,
                bar_y + 16 * scale,
                text=f"HEALING {progress:.0f}%",
                fill="#b0ffcb",
                font=(
                    "Consolas",
                    max(8, int(9 * scale)),
                    "bold"
                ),
                tags="dynamic"
            )

        elif (
            self.engine.john.health
            >= self.engine.john.max_health
        ):
            self.canvas.create_text(
                x,
                y + 31 * scale,
                text="HEALTH FULL",
                fill="#91ffc0",
                font=(
                    "Consolas",
                    max(8, int(9 * scale)),
                    "bold"
                ),
                tags="dynamic"
            )

        elif recovery.cooldown > 0:
            self.canvas.create_text(
                x,
                y + 31 * scale,
                text="RECHARGING",
                fill="#ffc77a",
                font=(
                    "Consolas",
                    max(8, int(8 * scale)),
                    "bold"
                ),
                tags="dynamic"
            )

        else:
            self.canvas.create_text(
                x,
                y + 31 * scale,
                text="+1 HP / 0.5s",
                fill="#91ffc0",
                font=(
                    "Consolas",
                    max(8, int(9 * scale)),
                    "bold"
                ),
                tags="dynamic"
            )
