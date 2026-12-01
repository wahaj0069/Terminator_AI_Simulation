
import math
import random

from config import CELL_SIZE


class SarahShield:
    def __init__(self, engine):
        self.engine = engine

        self.duration = 3.0
        self.recharge_time = 9.0
        self.radius = CELL_SIZE * 2

        self.active = False
        self.remaining = 0.0
        self.cooldown = 0.0

        self.activation_distance = CELL_SIZE * 4.5
        self.protection_distance = CELL_SIZE * 5

        self.animation_time = 0.0
        self.activation_count = 0

        self.random = random.Random(3901)

        self.particles = []

        for index in range(18):
            self.particles.append({
                "angle": index * math.tau / 18,
                "speed": self.random.uniform(0.7, 1.6),
                "size": self.random.uniform(1.3, 2.8),
                "offset": self.random.uniform(-4, 4)
            })

    def reset(self):
        self.active = False
        self.remaining = 0.0
        self.cooldown = 0.0
        self.animation_time = 0.0
        self.activation_count = 0

    def get_position(self):
        return self.engine.get_pixel_position(
            self.engine.sarah
        )

    def get_enemy_position(self):
        return self.engine.get_pixel_position(
            self.engine.t1000
        )

    def get_john_position(self):
        return self.engine.get_pixel_position(
            self.engine.john
        )

    def distance(self, first, second):
        return math.hypot(
            first[0] - second[0],
            first[1] - second[1]
        )

    def can_activate(self):
        return (
            not self.active
            and self.cooldown <= 0
            and self.engine.sarah.alive
            and self.engine.john.alive
            and self.engine.t1000.alive
        )

    def should_activate(self):
        if not self.can_activate():
            return False

        sarah = self.get_position()
        enemy = self.get_enemy_position()
        john = self.get_john_position()

        enemy_to_sarah = self.distance(
            enemy, sarah
        )

        enemy_to_john = self.distance(
            enemy, john
        )

        sarah_to_john = self.distance(
            sarah, john
        )

        if sarah_to_john > self.protection_distance:
            return False

        if enemy_to_sarah > self.activation_distance:
            return False

        if enemy_to_john > CELL_SIZE * 7:
            return False

        return True

    def activate(self):
        if not self.can_activate():
            return False

        self.active = True
        self.remaining = self.duration
        self.activation_count += 1

        return True

    def deactivate(self):
        if not self.active:
            return

        self.active = False
        self.remaining = 0.0
        self.cooldown = self.recharge_time

    def update(self, delta_time):
        self.animation_time += delta_time

        if not self.engine.sarah.alive:
            if self.active:
                self.deactivate()
            return

        if self.active:
            self.remaining -= delta_time

            if self.remaining <= 0:
                self.deactivate()

        elif self.cooldown > 0:
            self.cooldown = max(
                0.0,
                self.cooldown - delta_time
            )

        if self.should_activate():
            self.activate()

    def contains_point(self, x, y, extra_radius=0):
        if not self.active:
            return False

        sx, sy = self.get_position()

        return (
            math.hypot(x - sx, y - sy)
            < self.radius + extra_radius
        )

    def blocks_enemy_movement(self, old_x, old_y, new_x, new_y):
        if not self.active:
            return False

        sx, sy = self.get_position()

        old_distance = math.hypot(
            old_x - sx,
            old_y - sy
        )

        new_distance = math.hypot(
            new_x - sx,
            new_y - sy
        )

        collision_radius = self.radius + CELL_SIZE * 0.2

        if old_distance >= collision_radius:
            return new_distance < collision_radius

        return new_distance < old_distance

    def get_blocked_position(self, old_x, old_y, new_x, new_y):
        if not self.active:
            return new_x, new_y

        if not self.blocks_enemy_movement(
            old_x, old_y, new_x, new_y
        ):
            return new_x, new_y

        sx, sy = self.get_position()

        dx = new_x - sx
        dy = new_y - sy

        distance = math.hypot(dx, dy)

        if distance < 0.001:
            dx = old_x - sx
            dy = old_y - sy
            distance = math.hypot(dx, dy)

        if distance < 0.001:
            dx = 1.0
            dy = 0.0
            distance = 1.0

        radius = self.radius + CELL_SIZE * 0.2

        return (
            sx + dx / distance * radius,
            sy + dy / distance * radius
        )

    def get_charge_percentage(self):
        if self.active:
            return 100.0

        if self.cooldown <= 0:
            return 100.0

        return max(
            0.0,
            min(
                100.0,
                (
                    1.0
                    - self.cooldown / self.recharge_time
                ) * 100
            )
        )

    def get_status(self):
        if self.active:
            return "ACTIVE"

        if self.cooldown > 0:
            return "RECHARGING"

        return "READY"

    def draw(self, canvas, world_to_screen, scale):
        if not self.active:
            return

        sx, sy = self.get_position()
        cx, cy = world_to_screen(sx, sy)

        radius = self.radius * scale

        pulse = (
            1.0
            + math.sin(
                self.animation_time * 7
            ) * 0.035
        )

        outer = radius * pulse

        canvas.create_oval(
            cx - outer - 9 * scale,
            cy - outer - 9 * scale,
            cx + outer + 9 * scale,
            cy + outer + 9 * scale,
            fill="#116c91",
            outline="",
            stipple="gray12",
            tags="dynamic"
        )

        canvas.create_oval(
            cx - outer,
            cy - outer,
            cx + outer,
            cy + outer,
            fill="#168db9",
            outline="#78edff",
            width=max(2, 4 * scale),
            stipple="gray25",
            tags="dynamic"
        )

        inner = outer * 0.88

        canvas.create_oval(
            cx - inner,
            cy - inner,
            cx + inner,
            cy + inner,
            outline="#b6faff",
            width=max(1, 2 * scale),
            dash=(6, 6),
            tags="dynamic"
        )

        for particle in self.particles:
            angle = (
                particle["angle"]
                + self.animation_time * particle["speed"]
            )

            distance = (
                outer
                + particle["offset"] * scale
            )

            px = cx + math.cos(angle) * distance
            py = cy + math.sin(angle) * distance

            size = max(
                1,
                particle["size"] * scale
            )

            canvas.create_oval(
                px - size,
                py - size,
                px + size,
                py + size,
                fill="#c5ffff",
                outline="",
                tags="dynamic"
            )

        segments = 12

        for index in range(segments):
            angle1 = (
                math.tau * index / segments
                + self.animation_time * 0.3
            )

            angle2 = angle1 + 0.22

            x1 = cx + math.cos(angle1) * outer
            y1 = cy + math.sin(angle1) * outer

            x2 = cx + math.cos(angle2) * outer
            y2 = cy + math.sin(angle2) * outer

            canvas.create_line(
                x1, y1,
                x2, y2,
                fill="#e0ffff",
                width=max(1, 2 * scale),
                tags="dynamic"
            )

    def get_statistics(self):
        return {
            "active": self.active,
            "status": self.get_status(),
            "duration": self.duration,
            "remaining": round(
                max(0, self.remaining),
                2
            ),
            "cooldown": round(
                max(0, self.cooldown),
                2
            ),
            "charge": round(
                self.get_charge_percentage(),
                1
            ),
            "radius_tiles": self.radius / CELL_SIZE,
            "activations": self.activation_count
        }
