
import math
import random

from config import (
    CELL_SIZE,
    GRID_ROWS,
    GRID_COLS,
    RANDOM_SEED
)


class EnergyOrb:
    def __init__(self, x, y, orb_id):
        self.x = float(x)
        self.y = float(y)

        self.orb_id = orb_id

        self.radius = 10
        self.energy_value = 30

        self.phase = random.uniform(
            0, math.tau
        )

        self.rotation_speed = random.uniform(
            1.5, 3.0
        )

        self.float_speed = random.uniform(
            1.5, 2.5
        )

        self.active = True
        self.age = 0.0

    def update(self, delta_time):
        self.age += delta_time

    def get_float_offset(self):
        return math.sin(
            self.age * self.float_speed
            + self.phase
        ) * 4

    def get_pulse(self):
        return (
            1.0
            + math.sin(
                self.age * 4
                + self.phase
            ) * 0.15
        )

    def get_particles(self):
        particles = []

        for index in range(4):
            angle = (
                self.age * self.rotation_speed
                + self.phase
                + index * math.tau / 4
            )

            distance = (
                13
                + math.sin(
                    self.age * 3 + index
                ) * 2
            )

            px = (
                self.x
                + math.cos(angle) * distance
            )

            py = (
                self.y
                + self.get_float_offset()
                + math.sin(angle) * distance * 0.5
            )

            particles.append((px, py))

        return particles

    def collides_with(self, x, y, radius=10):
        distance = math.hypot(
            self.x - x,
            self.y - y
        )

        return distance <= self.radius + radius


class EnergyOrbManager:
    def __init__(self, environment):
        self.environment = environment

        self.random = random.Random(
            RANDOM_SEED + 100
        )

        self.orbs = []
        self.next_orb_id = 1

        self.max_orbs = 8
        self.initial_orbs = 5

        self.spawn_interval = 8.0
        self.spawn_timer = 0.0

        self.total_collected = 0
        self.total_energy_restored = 0

        self.reset()

    def reset(self):
        self.orbs.clear()

        self.next_orb_id = 1
        self.spawn_timer = 0.0

        self.total_collected = 0
        self.total_energy_restored = 0

        for _ in range(self.initial_orbs):
            self.spawn_orb()

    def find_spawn_position(self):
        for _ in range(150):
            row = self.random.randint(
                1, GRID_ROWS - 2
            )

            col = self.random.randint(
                1, GRID_COLS - 2
            )

            if not self.environment.is_walkable(
                row, col
            ):
                continue

            # Keep orbs away from building edges.
            safe = True

            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if not self.environment.is_walkable(
                        row + dr,
                        col + dc
                    ):
                        safe = False
                        break

                if not safe:
                    break

            if not safe:
                continue

            x = (
                col + 0.5
            ) * CELL_SIZE

            y = (
                row + 0.5
            ) * CELL_SIZE

            too_close = False

            for orb in self.orbs:
                if math.hypot(
                    orb.x - x,
                    orb.y - y
                ) < CELL_SIZE * 3:
                    too_close = True
                    break

            if too_close:
                continue

            return x, y

        return None

    def spawn_orb(self):
        if len(self.orbs) >= self.max_orbs:
            return None

        position = self.find_spawn_position()

        if position is None:
            return None

        x, y = position

        orb = EnergyOrb(
            x, y,
            self.next_orb_id
        )

        self.next_orb_id += 1

        self.orbs.append(orb)

        return orb

    def update(self, delta_time):
        for orb in self.orbs:
            orb.update(delta_time)

        self.spawn_timer += delta_time

        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer = 0.0

            if len(self.orbs) < self.max_orbs:
                self.spawn_orb()

    def collect_near(self, x, y, agent):
        if not agent.alive:
            return []

        collected = []

        for orb in self.orbs[:]:
            if not orb.collides_with(x, y):
                continue

            energy_before = agent.energy

            agent.restore_energy(
                orb.energy_value
            )

            energy_gained = max(
                0,
                agent.energy - energy_before
            )

            self.total_collected += 1

            self.total_energy_restored += (
                energy_gained
            )

            collected.append({
                "orb_id": orb.orb_id,
                "energy_gained": energy_gained,
                "x": orb.x,
                "y": orb.y
            })

            self.orbs.remove(orb)

        return collected

    def get_statistics(self):
        return {
            "active_orbs": len(self.orbs),
            "max_orbs": self.max_orbs,
            "total_collected": self.total_collected,
            "total_energy_restored": (
                self.total_energy_restored
            ),
            "next_spawn_in": round(
                max(
                    0,
                    self.spawn_interval
                    - self.spawn_timer
                ),
                2
            )
        }
