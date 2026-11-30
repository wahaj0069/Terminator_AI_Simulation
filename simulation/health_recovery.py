
import math

from config import CELL_SIZE


class HealthRecoverySystem:

    def __init__(self, engine):
        self.engine = engine
        self.environment = engine.environment

        self.heal_threshold = 55
        self.heal_amount = 1
        self.heal_duration = 0.5
        self.cooldown_duration = 3.0

        self.healing = False
        self.healing_timer = 0.0
        self.cooldown = 0.0

        self.starting_health = 0
        self.total_heals = 0
        self.total_health_restored = 0

        self.hospital_position = self.find_hospital_entrance()

    def reset(self):
        self.healing = False
        self.healing_timer = 0.0
        self.cooldown = 0.0
        self.starting_health = 0
        self.total_heals = 0
        self.total_health_restored = 0

    def find_hospital_entrance(self):
        hospital = self.environment.get_location("Hospital")

        if not isinstance(hospital, dict):
            return None

        bounds = hospital.get("bounds")

        if bounds is None:
            return None

        top, left, bottom, right = bounds

        candidates = []

        for col in range(left, right + 1):
            candidates.append((top - 1, col))
            candidates.append((bottom + 1, col))

        for row in range(top, bottom + 1):
            candidates.append((row, left - 1))
            candidates.append((row, right + 1))

        center_row = (top + bottom) / 2
        center_col = (left + right) / 2

        valid = []

        for row, col in candidates:
            if not self.environment.is_walkable(row, col):
                continue

            if self.environment.get_tile(row, col) == "hazard":
                continue

            distance = math.hypot(
                row - center_row,
                col - center_col
            )

            nearby_hazards = 0

            for dr, dc in (
                (-1, 0),
                (1, 0),
                (0, -1),
                (0, 1)
            ):
                if self.environment.get_tile(
                    row + dr,
                    col + dc
                ) == "hazard":
                    nearby_hazards += 1

            score = distance + nearby_hazards * 20

            valid.append((score, row, col))

        if not valid:
            return None

        valid.sort()

        return valid[0][1], valid[0][2]

    def get_hospital_position(self):
        return self.hospital_position

    def is_at_hospital(self, agent):
        if self.hospital_position is None:
            return False

        x, y = self.engine.get_pixel_position(agent)

        row, col = self.hospital_position

        hospital_x = (col + 0.5) * CELL_SIZE
        hospital_y = (row + 0.5) * CELL_SIZE

        distance = math.hypot(
            x - hospital_x,
            y - hospital_y
        )

        return distance <= CELL_SIZE * 0.75

    def needs_healing(self, agent):
        if not agent.alive:
            return False

        if self.hospital_position is None:
            return False

        if self.healing:
            return True

        if self.cooldown > 0:
            return False

        return agent.health <= self.heal_threshold

    def can_start_healing(self, agent):
        return (
            agent.alive
            and agent.health < agent.max_health
            and self.cooldown <= 0
            and not self.healing
            and self.is_at_hospital(agent)
        )

    def start_healing(self, agent):
        if not self.can_start_healing(agent):
            return False

        self.healing = True
        self.healing_timer = 0.0
        self.starting_health = agent.health

        agent.set_state("healing")

        self.engine.log_event(
            agent,
            "HEALING_STARTED",
            "Entered medical recovery zone",
            self.hospital_position
        )

        return True

    def cancel_healing(self, agent):
        if not self.healing:
            return

        self.healing = False
        self.healing_timer = 0.0

        self.engine.log_event(
            agent,
            "HEALING_INTERRUPTED",
            "John left the medical recovery zone",
            self.hospital_position
        )

    def complete_healing(self, agent):
        self.healing = False
        self.healing_timer = 0.0
        self.cooldown = self.cooldown_duration

        self.total_heals += 1

        agent.set_state("recovered")

        self.engine.log_event(
            agent,
            "HEALING_COMPLETED",
            "John recovered to maximum health",
            self.hospital_position
        )

    def update(self, delta_time):
        john = self.engine.john

        self.cooldown = max(
            0.0,
            self.cooldown - delta_time
        )

        if not john.alive:
            self.healing = False
            self.healing_timer = 0.0
            return

        if self.healing:
            if not self.is_at_hospital(john):
                self.cancel_healing(john)
                return

            if john.health >= john.max_health:
                self.complete_healing(john)
                return

            john.set_state("healing")

            self.healing_timer += delta_time

            while self.healing_timer >= self.heal_duration:
                self.healing_timer -= self.heal_duration

                previous_health = john.health

                john.heal(self.heal_amount)

                restored = max(
                    0,
                    john.health - previous_health
                )

                self.total_health_restored += restored

                if john.health >= john.max_health:
                    self.complete_healing(john)
                    return

        elif self.can_start_healing(john):
            self.start_healing(john)

    def get_statistics(self):
        john = self.engine.john

        if self.healing:
            needed = max(
                1,
                john.max_health - self.starting_health
            )

            recovered = max(
                0,
                john.health - self.starting_health
            )

            progress = min(
                100.0,
                recovered / needed * 100
            )
        else:
            progress = 0.0

        return {
            "hospital_position": self.hospital_position,
            "healing": self.healing,
            "healing_progress": round(progress, 1),
            "cooldown": round(self.cooldown, 2),
            "total_heals": self.total_heals,
            "total_health_restored": round(
                self.total_health_restored,
                2
            )
        }
