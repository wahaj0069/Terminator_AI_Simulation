
import tkinter as tk
import math

from config import (
    WORLD_WIDTH,
    WORLD_HEIGHT,
    AGENT_COLORS
)


class GameplayRendererUI:

    def prepare_city(self, width, height):
        if (
            self.city_ready
            and width == self.city_width
            and height == self.city_height
        ):
            return

        self.canvas.delete("all")
        self.city_width = width
        self.city_height = height

        self.world_scale = min(
            width / WORLD_WIDTH,
            height / WORLD_HEIGHT
        )

        self.world_offset_x = (
            width - WORLD_WIDTH * self.world_scale
        ) / 2

        self.world_offset_y = (
            height - WORLD_HEIGHT * self.world_scale
        ) / 2

        self.renderer.draw()

        self.canvas.addtag_withtag("city", "world")
        self.canvas.dtag("city", "world")

        self.canvas.scale(
            "city", 0, 0,
            self.world_scale,
            self.world_scale
        )

        self.canvas.move(
            "city",
            self.world_offset_x,
            self.world_offset_y
        )

        self.city_ready = True

    def world_to_screen(self, x, y):
        return (
            x * self.world_scale + self.world_offset_x,
            y * self.world_scale + self.world_offset_y
        )

    def draw_energy_orbs(self):
        scale = self.world_scale

        for orb in self.engine.energy_orbs.orbs:
            x, y = self.world_to_screen(orb.x, orb.y)

            y += orb.get_float_offset() * scale
            radius = orb.radius * scale * orb.get_pulse()

            self.canvas.create_oval(
                x - radius * 2,
                y - radius * 2,
                x + radius * 2,
                y + radius * 2,
                fill="#14506a",
                outline="",
                stipple="gray25",
                tags="dynamic"
            )

            self.canvas.create_oval(
                x - radius * 1.4,
                y - radius * 1.4,
                x + radius * 1.4,
                y + radius * 1.4,
                fill="#087da9",
                outline="#1bd7ff",
                width=max(1, scale),
                tags="dynamic"
            )

            self.canvas.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill="#0bc6f2",
                outline="#91f8ff",
                width=max(1, 2 * scale),
                tags="dynamic"
            )

            self.canvas.create_oval(
                x - radius * 0.48,
                y - radius * 0.48,
                x + radius * 0.48,
                y + radius * 0.48,
                fill="#e1ffff",
                outline="",
                tags="dynamic"
            )

            for index, (px, py) in enumerate(
                orb.get_particles()
            ):
                sx, sy = self.world_to_screen(px, py)

                particle_radius = max(
                    1.5,
                    (2.2 if index % 2 == 0 else 1.6) * scale
                )

                self.canvas.create_oval(
                    sx - particle_radius,
                    sy - particle_radius,
                    sx + particle_radius,
                    sy + particle_radius,
                    fill=(
                        "#a6ffff"
                        if index % 2 == 0
                        else "#39cfff"
                    ),
                    outline="",
                    tags="dynamic"
                )

    def character_palette(self, agent_type):
        palettes = {
            "john": {
                "skin": "#e7b58c",
                "hair": "#5a3428",
                "body": "#2768a5",
                "body_light": "#438ac7",
                "legs": "#30394b",
                "boots": "#171e2b"
            },
            "t800": {
                "skin": "#bd967c",
                "hair": "#17191c",
                "body": "#24292e",
                "body_light": "#454c51",
                "legs": "#22262c",
                "boots": "#101215"
            },
            "t1000": {
                "skin": "#c8b9ac",
                "hair": "#313942",
                "body": "#71818e",
                "body_light": "#b1c2cf",
                "legs": "#53616e",
                "boots": "#242c35"
            },
            "sarah": {
                "skin": "#d8a47e",
                "hair": "#64402d",
                "body": "#6a6745",
                "body_light": "#96936c",
                "legs": "#343d35",
                "boots": "#222821"
            },
            "police": {
                "skin": "#cfa184",
                "hair": "#202631",
                "body": "#263b63",
                "body_light": "#49658c",
                "legs": "#202d48",
                "boots": "#151b2a"
            }
        }

        return palettes.get(
            agent_type,
            palettes["john"]
        )

    def draw_agent(self, agent):
        if not agent.alive:
            return

        px, py = self.engine.get_pixel_position(agent)
        cx, cy = self.world_to_screen(px, py)

        scale = max(0.5, self.world_scale)
        palette = self.character_palette(
            agent.agent_type
        )

        direction = (
            self.engine.movement.get_direction(agent)
        )
        moving = (
            self.engine.movement.is_moving(agent)
        )

        angle = math.radians(direction)
        forward_x = math.cos(angle)
        forward_y = math.sin(angle)
        side_x = -forward_y
        side_y = forward_x

        walk = 0.0

        if moving:
            walk = math.sin(
                self.animation_time * 16
                + (px + py) * 0.01
            )

        leg_swing = walk * 4.0
        arm_swing = -walk * 3.0

        def point(forward, side):
            return (
                cx + (
                    forward_x * forward
                    + side_x * side
                ) * scale,
                cy + (
                    forward_y * forward
                    + side_y * side
                ) * scale
            )

        def polygon(coords, fill):
            values = []

            for forward, side in coords:
                x, y = point(forward, side)
                values.extend([x, y])

            self.canvas.create_polygon(
                values,
                fill=fill,
                outline="",
                tags="dynamic"
            )

        def oval(forward, side, radius, fill):
            x, y = point(forward, side)

            self.canvas.create_oval(
                x - radius * scale,
                y - radius * scale,
                x + radius * scale,
                y + radius * scale,
                fill=fill,
                outline="",
                tags="dynamic"
            )

        def line(start, end, fill, width):
            x1, y1 = point(*start)
            x2, y2 = point(*end)

            self.canvas.create_line(
                x1, y1, x2, y2,
                fill=fill,
                width=max(1, width * scale),
                capstyle=tk.ROUND,
                tags="dynamic"
            )

        self.canvas.create_oval(
            cx - 10 * scale,
            cy - 7 * scale,
            cx + 10 * scale,
            cy + 8 * scale,
            fill="#182126",
            outline="",
            stipple="gray50",
            tags="dynamic"
        )

        for side, swing in [
            (-4, leg_swing),
            (4, -leg_swing)
        ]:
            line(
                (-3, side),
                (-10 + swing, side),
                palette["legs"],
                5
            )

            oval(
                -11 + swing,
                side,
                2.8,
                palette["boots"]
            )

        for side, swing in [
            (-9, arm_swing),
            (9, -arm_swing)
        ]:
            line(
                (3, side * 0.65),
                (-4 + swing, side),
                palette["body"],
                4
            )

            oval(
                -5 + swing,
                side,
                2.2,
                palette["skin"]
            )

        polygon(
            [
                (7, -7),
                (7, 7),
                (-7, 7),
                (-7, -7)
            ],
            palette["body"]
        )

        polygon(
            [
                (6, -3),
                (6, 3),
                (-4, 3),
                (-4, -3)
            ],
            palette["body_light"]
        )

        oval(8, 0, 5.5, palette["skin"])
        line(
            (11, -4),
            (12, 4),
            palette["hair"],
            4
        )

        if agent.agent_type == "t800":
            line(
                (9, -4),
                (9, 4),
                "#080c10",
                3
            )
            line(
                (2, -4),
                (-3, -4),
                "#b6b9bb",
                2
            )

        elif agent.agent_type == "t1000":
            line(
                (4, -5),
                (4, 5),
                "#d8e8f2",
                2
            )

        elif agent.agent_type == "police":
            line(
                (13, -5),
                (13, 5),
                "#16233c",
                4
            )
            oval(
                3, 4, 1.5,
                "#e6c65a"
            )

        elif agent.agent_type == "sarah":
            line(
                (5, -6),
                (-2, -7),
                palette["hair"],
                3
            )

        maximum = max(1, agent.max_health)

        health_ratio = max(
            0,
            min(1, agent.health / maximum)
        )

        bar_width = 31 * scale
        bar_height = max(3, 4 * scale)
        bar_y = cy - 23 * scale

        self.canvas.create_rectangle(
            cx - bar_width / 2,
            bar_y,
            cx + bar_width / 2,
            bar_y + bar_height,
            fill="#64212c",
            outline="#10151b",
            tags="dynamic"
        )

        self.canvas.create_rectangle(
            cx - bar_width / 2,
            bar_y,
            cx - bar_width / 2
            + bar_width * health_ratio,
            bar_y + bar_height,
            fill="#38df79",
            outline="",
            tags="dynamic"
        )

        names = {
            "john": "JOHN",
            "t800": "T-800",
            "t1000": "T-1000",
            "sarah": "SARAH"
        }

        if agent.agent_type in names:
            self.canvas.create_text(
                cx,
                cy - 29 * scale,
                text=names[agent.agent_type],
                fill=AGENT_COLORS.get(
                    agent.agent_type,
                    "#ffffff"
                ),
                font=(
                    "Consolas",
                    max(7, int(9 * scale)),
                    "bold"
                ),
                tags="dynamic"
            )

    def draw_sarah_shield(self):
        shield = self.engine.sarah_shield

        if not shield.active:
            return

        shield.draw(
            self.canvas,
            self.world_to_screen,
            self.world_scale
        )

    def update_pickup_effects(self, delta_time):
        collected = (
            self.engine.energy_orbs.total_collected
        )

        if collected > self.last_collected:
            difference = (
                collected - self.last_collected
            )

            x, y = (
                self.engine.get_pixel_position(
                    self.engine.john
                )
            )

            for _ in range(difference):
                self.pickup_effects.append({
                    "x": x,
                    "y": y,
                    "age": 0.0,
                    "duration": 1.2
                })

        self.last_collected = collected

        for effect in self.pickup_effects:
            effect["age"] += delta_time

        self.pickup_effects = [
            effect
            for effect in self.pickup_effects
            if effect["age"] < effect["duration"]
        ]

    def draw_pickup_effects(self):
        for effect in self.pickup_effects:
            x, y = self.world_to_screen(
                effect["x"],
                effect["y"]
            )

            progress = (
                effect["age"] / effect["duration"]
            )

            y -= (
                20 + progress * 28
            ) * self.world_scale

            self.canvas.create_text(
                x, y,
                text="+30 ENERGY",
                fill=(
                    "#e0ffff"
                    if progress < 0.5
                    else "#4acbe8"
                ),
                font=(
                    "Consolas",
                    max(
                        8,
                        int(12 * self.world_scale)
                    ),
                    "bold"
                ),
                tags="dynamic"
            )
