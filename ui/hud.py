
import tkinter as tk
import math

from config import CELL_SIZE, GRID_ROWS, GRID_COLS, AGENT_COLORS


class HUDUI:

    def draw_compact_bar(
        self, x, y, width, height, value, maximum, color
    ):
        ratio = max(
            0,
            min(1, value / max(1, maximum))
        )

        self.canvas.create_rectangle(
            x, y,
            x + width, y + height,
            fill="#293341",
            outline="#405266",
            width=1,
            tags="ui"
        )

        if ratio > 0:
            self.canvas.create_rectangle(
                x + 1, y + 1,
                x + max(1, (width - 2) * ratio),
                y + height - 1,
                fill=color,
                outline="",
                tags="ui"
            )

    def create_minimap_image(self):
        scale = 2

        self.minimap_image = tk.PhotoImage(
            width=GRID_COLS * scale,
            height=GRID_ROWS * scale
        )

        colors = {
            "ground": "#35543c",
            "road": "#4b5261",
            "sidewalk": "#84919a",
            "building": "#253447",
            "park": "#388f51",
            "safe_zone": "#2bef6a",
            "hazard": "#e13d45",
            "water": "#286ca0",
            "obstacle": "#c98a50"
        }

        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                tile = self.environment.get_tile(row, col)

                self.minimap_image.put(
                    colors.get(tile, "#35543c"),
                    to=(
                        col * scale,
                        row * scale,
                        (col + 1) * scale,
                        (row + 1) * scale
                    )
                )

    def draw_minimap(self, width, height):
        scale = 2
        map_width = GRID_COLS * scale
        map_height = GRID_ROWS * scale

        x0 = width - map_width - 14
        y0 = height - map_height - 15

        self.draw_panel(
            x0 - 6, y0 - 20,
            x0 + map_width + 6,
            y0 + map_height + 6
        )

        self.draw_text(
            x0, y0 - 17,
            "MAP",
            9, "#b7d7ea",
            "nw", True
        )

        self.canvas.create_image(
            x0, y0,
            image=self.minimap_image,
            anchor="nw",
            tags="ui"
        )

        for orb in self.engine.energy_orbs.orbs:
            cx = x0 + orb.x / CELL_SIZE * scale
            cy = y0 + orb.y / CELL_SIZE * scale

            self.canvas.create_oval(
                cx - 1.5, cy - 1.5,
                cx + 1.5, cy + 1.5,
                fill="#70f4ff",
                outline="",
                tags="ui"
            )

        for agent in self.engine.agents:
            if not agent.alive:
                continue

            px, py = self.engine.get_pixel_position(agent)

            cx = x0 + px / CELL_SIZE * scale
            cy = y0 + py / CELL_SIZE * scale
            radius = 2.5 if agent is self.engine.john else 1.7

            self.canvas.create_oval(
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius,
                fill=AGENT_COLORS.get(
                    agent.agent_type,
                    "#ffffff"
                ),
                outline="",
                tags="ui"
            )

    def draw_sarah_shield_status(self):
        shield = self.engine.sarah_shield

        if shield.active:
            status = f"SHIELD ACTIVE {shield.remaining:.1f}s"
            color = "#66f5ff"

        elif shield.cooldown > 0:
            status = f"SHIELD RECHARGE {shield.cooldown:.1f}s"
            color = "#ffce7a"

        else:
            status = "SHIELD READY"
            color = "#5fffa4"

        self.draw_text(
            20, 108,
            status,
            9, color,
            "nw", True
        )

        self.draw_compact_bar(
            20, 125,
            145, 5,
            shield.get_charge_percentage(),
            100, color
        )

    def draw_hud(self, width, height):
        john = self.engine.john
        t800 = self.engine.t800
        sarah = self.engine.sarah
        t1000 = self.engine.t1000

        mission = self.mission.get_statistics()

        self.draw_panel(10, 10, 260, 137)

        self.draw_text(
            20, 17,
            "JOHN CONNOR",
            12, "#60aeff",
            "nw", True
        )

        self.draw_text(
            20, 42,
            "HP",
            9, "#e2edf7",
            "nw", True
        )

        self.draw_compact_bar(
            51, 43, 145, 11,
            john.health,
            john.max_health,
            "#35d66f"
        )

        self.draw_text(
            204, 41,
            f"{int(john.health)}",
            10, "#ffffff",
            "nw", True
        )

        self.draw_text(
            20, 65,
            "EN",
            9, "#e2edf7",
            "nw", True
        )

        self.draw_compact_bar(
            51, 66, 145, 11,
            john.energy,
            john.max_energy,
            "#2b9af0"
        )

        self.draw_text(
            204, 64,
            f"{int(john.energy)}",
            10, "#ffffff",
            "nw", True
        )

        self.draw_text(
            20, 88,
            f"T-800 {int(t800.health)}    SARAH {int(sarah.health)}",
            9, "#a6d9b5",
            "nw"
        )

        self.draw_sarah_shield_status()

        panel_width = 245
        x1 = width - panel_width - 70

        self.draw_panel(
            x1, 10,
            x1 + panel_width, 105
        )

        self.draw_text(
            x1 + 10, 17,
            "REACH THE SAFE ZONE",
            11, "#ffd166",
            "nw", True
        )

        self.draw_text(
            x1 + 10, 39,
            f"T-1000 HP: {int(t1000.health)}",
            9, "#ff8e96",
            "nw"
        )

        self.draw_text(
            x1 + 10, 57,
            f"THREAT: {mission['danger_level']}",
            9, mission["danger_color"],
            "nw", True
        )

        self.draw_compact_bar(
            x1 + 105, 59,
            126, 8,
            mission["danger_score"],
            100,
            mission["danger_color"]
        )

        enemy_distance = mission["distance_to_enemy"]

        distance_text = (
            f"ENEMY {enemy_distance:.0f} tiles"
            if enemy_distance is not None
            else "ENEMY ELIMINATED"
        )

        self.draw_text(
            x1 + 10, 79,
            f"{distance_text}  |  SAFE "
            f"{mission['distance_to_safe_zone']:.0f}",
            9, "#c2d5e6",
            "nw"
        )

        self.add_button(
            width - 62, 10,
            52, 32,
            "MENU",
            self.open_pause_menu
        )

        status_width = min(width - 145, 500)

        self.draw_panel(
            10, height - 35,
            status_width, height - 10
        )

        self.draw_text(
            18, height - 29,
            f"TIME {self.engine.simulation_time:.0f}s   "
            f"{self.mode.upper()}   "
            f"{self.engine.speed_multiplier:.1f}x   "
            f"ORBS {self.engine.energy_orbs.total_collected}",
            9, "#dcecff",
            "nw"
        )

        self.draw_minimap(width, height)
        self.draw_mission_warnings(width, height)

    def draw_mission_warnings(self, width, height):
        mission = self.mission.get_statistics()

        if mission["warning"]:
            pulse = (
                math.sin(self.animation_time * 7) + 1
            ) / 2

            color = (
                "#ff4356"
                if pulse > 0.5
                else "#ffad58"
            )

            warning_width = min(380, width - 300)
            cx = width / 2

            self.canvas.create_rectangle(
                cx - warning_width / 2,
                12,
                cx + warning_width / 2,
                45,
                fill="#391821",
                outline=color,
                width=1,
                tags="ui"
            )

            self.draw_text(
                cx, 28,
                mission["warning"],
                10, color,
                bold=True
            )

        notifications = self.mission.get_active_notifications()

        for index, message in enumerate(notifications[-2:]):
            self.draw_text(
                width / 2,
                height - 65 - index * 23,
                message,
                9, "#ffe19c",
                bold=True
            )
