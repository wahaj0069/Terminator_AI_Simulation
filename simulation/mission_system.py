
import math
from config import CELL_SIZE


class MissionSystem:
    def __init__(self, engine):
        self.engine = engine

        self.mission_name = "PROTECT JOHN CONNOR"
        self.objective = "Reach the Safe Zone"

        self.status = "ACTIVE"
        self.danger_level = "LOW"
        self.danger_score = 0

        self.distance_to_safe_zone = 0.0
        self.distance_to_enemy = float("inf")

        self.warning = ""
        self.warning_timer = 0.0

        self.survival_time = 0.0
        self.orbs_collected = 0

        self.completed = False
        self.failed = False

        self.last_danger_level = "LOW"
        self.last_health = 100
        self.last_energy = 100

        self.notifications = []

        self.safe_zone_position = (18, 45)

        self.reset()

    def reset(self):
        self.status = "ACTIVE"
        self.danger_level = "LOW"
        self.last_danger_level = "LOW"
        self.danger_score = 0

        self.warning = ""
        self.warning_timer = 0.0

        self.survival_time = 0.0
        self.orbs_collected = 0

        self.completed = False
        self.failed = False

        self.notifications = []

        self.last_health = self.engine.john.health
        self.last_energy = self.engine.john.energy

        self.update_distances()

    def get_safe_zone_position(self):
        return self.safe_zone_position

    def get_distance_to_safe_zone(self):
        john = self.engine.john

        john_x, john_y = self.engine.get_pixel_position(
            john
        )

        row, col = self.get_safe_zone_position()

        target_x = (col + 0.5) * CELL_SIZE
        target_y = (row + 0.5) * CELL_SIZE

        return math.hypot(
            target_x - john_x,
            target_y - john_y
        ) / CELL_SIZE

    def update_distances(self):
        self.distance_to_safe_zone = (
            self.get_distance_to_safe_zone()
        )

        john = self.engine.john
        enemy = self.engine.t1000

        if enemy.alive and john.alive:
            self.distance_to_enemy = (
                self.engine.distance(john, enemy)
            )
        else:
            self.distance_to_enemy = float("inf")

    def calculate_danger(self):
        john = self.engine.john

        if not john.alive:
            self.danger_score = 100
            self.danger_level = "CRITICAL"
            return

        score = 0

        distance = self.distance_to_enemy

        if distance <= 2:
            score += 65
        elif distance <= 4:
            score += 45
        elif distance <= 7:
            score += 25
        elif distance <= 10:
            score += 10

        health_ratio = (
            john.health / max(1, john.max_health)
        )

        if health_ratio <= 0.2:
            score += 35
        elif health_ratio <= 0.4:
            score += 20
        elif health_ratio <= 0.6:
            score += 10

        energy_ratio = (
            john.energy / max(1, john.max_energy)
        )

        if energy_ratio <= 0.1:
            score += 15
        elif energy_ratio <= 0.25:
            score += 8

        if not self.engine.t800.alive:
            score += 10

        if not self.engine.sarah.alive:
            score += 5

        self.danger_score = min(100, score)

        if self.danger_score >= 75:
            self.danger_level = "CRITICAL"
        elif self.danger_score >= 45:
            self.danger_level = "HIGH"
        elif self.danger_score >= 20:
            self.danger_level = "MODERATE"
        else:
            self.danger_level = "LOW"

    def add_notification(self, message, duration=3.0):
        if self.notifications:
            if self.notifications[-1]["message"] == message:
                return

        self.notifications.append({
            "message": message,
            "duration": duration,
            "age": 0.0
        })

        if len(self.notifications) > 6:
            self.notifications.pop(0)

    def set_warning(self, message, duration=2.5):
        if message != self.warning:
            self.warning = message
            self.warning_timer = duration

    def update_warnings(self):
        john = self.engine.john

        if self.completed or self.failed:
            return

        if self.distance_to_enemy <= 2.5:
            self.set_warning(
                "DANGER: T-1000 IS VERY CLOSE!"
            )

        elif self.distance_to_enemy <= 5:
            self.set_warning(
                "WARNING: T-1000 APPROACHING!"
            )

        elif john.health <= 25:
            self.set_warning(
                "CRITICAL HEALTH!"
            )

        elif john.energy <= 10:
            self.set_warning(
                "LOW ENERGY: COLLECT CYAN ORBS!"
            )

        elif self.danger_level == "HIGH":
            self.set_warning(
                "HIGH THREAT LEVEL!"
            )

    def update_notifications(self, delta_time):
        for notification in self.notifications:
            notification["age"] += delta_time

        self.notifications = [
            notification
            for notification in self.notifications
            if notification["age"] < notification["duration"]
        ]

        if self.warning_timer > 0:
            self.warning_timer = max(
                0.0,
                self.warning_timer - delta_time
            )

            if self.warning_timer == 0:
                self.warning = ""

    def update_progress(self):
        john = self.engine.john

        self.survival_time = (
            self.engine.simulation_time
        )

        self.orbs_collected = (
            self.engine.energy_orbs.total_collected
        )

        if john.health < self.last_health:
            self.add_notification(
                "JOHN HAS TAKEN DAMAGE!"
            )

        if (
            john.energy <= 20
            and self.last_energy > 20
        ):
            self.add_notification(
                "ENERGY LOW: FIND AN ENERGY ORB!"
            )

        if self.danger_level != self.last_danger_level:
            if self.danger_level in ("HIGH", "CRITICAL"):
                self.add_notification(
                    f"THREAT LEVEL: {self.danger_level}"
                )

        self.last_health = john.health
        self.last_energy = john.energy
        self.last_danger_level = self.danger_level

    def check_mission_status(self):
        if self.completed or self.failed:
            return

        if not self.engine.john.alive:
            self.failed = True
            self.status = "FAILED"
            self.objective = "John Connor was terminated"

            self.add_notification(
                "MISSION FAILED",
                6.0
            )
            return

        if self.engine.john.safe_zone_reached:
            self.completed = True
            self.status = "SUCCESS"
            self.objective = "John reached the Safe Zone"

            self.add_notification(
                "MISSION COMPLETE",
                6.0
            )
            return

        if not self.engine.t1000.alive:
            self.completed = True
            self.status = "SUCCESS"
            self.objective = "T-1000 was defeated"

            self.add_notification(
                "RESISTANCE VICTORY",
                6.0
            )

    def update(self, delta_time):
        if self.completed or self.failed:
            self.update_notifications(delta_time)
            return

        self.update_distances()
        self.calculate_danger()
        self.update_progress()
        self.update_warnings()
        self.check_mission_status()
        self.update_notifications(delta_time)

    def get_danger_color(self):
        colors = {
            "LOW": "#36dc7c",
            "MODERATE": "#f4cf58",
            "HIGH": "#ff944d",
            "CRITICAL": "#ff4056"
        }

        return colors.get(
            self.danger_level,
            "#ffffff"
        )

    def get_mission_progress(self):
        start_distance = 40.0

        remaining = max(
            0.0,
            self.distance_to_safe_zone
        )

        progress = (
            1.0 - remaining / start_distance
        )

        return max(
            0.0,
            min(1.0, progress)
        )

    def get_active_notifications(self):
        return [
            notification["message"]
            for notification in self.notifications
        ]

    def get_statistics(self):
        return {
            "mission": self.mission_name,
            "objective": self.objective,
            "status": self.status,
            "danger_level": self.danger_level,
            "danger_score": self.danger_score,
            "danger_color": self.get_danger_color(),
            "distance_to_safe_zone": round(
                self.distance_to_safe_zone,
                1
            ),
            "distance_to_enemy": (
                round(self.distance_to_enemy, 1)
                if math.isfinite(self.distance_to_enemy)
                else None
            ),
            "progress": round(
                self.get_mission_progress() * 100,
                1
            ),
            "survival_time": round(
                self.survival_time,
                1
            ),
            "orbs_collected": self.orbs_collected,
            "warning": self.warning,
            "completed": self.completed,
            "failed": self.failed,
            "notifications": (
                self.get_active_notifications()
            )
        }
