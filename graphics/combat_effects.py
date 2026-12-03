
import math
import random


class CombatEffect:
    def __init__(self, x, y, effect_type, color, damage=0):
        self.x = float(x)
        self.y = float(y)
        self.effect_type = effect_type
        self.color = color
        self.damage = damage
        self.age = 0.0
        self.duration = 0.55 if effect_type == "hit" else 0.35
        self.particles = []

        count = 9 if effect_type == "hit" else 5

        for index in range(count):
            angle = math.tau * index / count
            angle += random.uniform(-0.25, 0.25)

            speed = random.uniform(35, 85)

            self.particles.append({
                "x": self.x,
                "y": self.y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "radius": random.uniform(1.5, 3.5)
            })

    def update(self, delta_time):
        self.age += delta_time

        for particle in self.particles:
            particle["x"] += particle["vx"] * delta_time
            particle["y"] += particle["vy"] * delta_time
            particle["vx"] *= max(0.0, 1.0 - delta_time * 3)
            particle["vy"] *= max(0.0, 1.0 - delta_time * 3)

    def is_alive(self):
        return self.age < self.duration

    def get_progress(self):
        return min(1.0, self.age / self.duration)


class CombatEffectsManager:
    def __init__(self):
        self.effects = []
        self.previous_health = {}
        self.john_flash = 0.0

    def reset(self):
        self.effects.clear()
        self.previous_health.clear()
        self.john_flash = 0.0

    def register_agents(self, agents):
        self.previous_health = {
            agent: agent.health
            for agent in agents
        }

    def detect_damage(self, engine):
        for agent in engine.agents:
            previous = self.previous_health.get(
                agent, agent.health
            )

            if agent.health < previous:
                damage = previous - agent.health

                x, y = engine.get_pixel_position(agent)

                if agent.agent_type == "t1000":
                    color = "#b9e9ff"
                elif agent.agent_type == "t800":
                    color = "#ffd36a"
                else:
                    color = "#ff5c66"

                self.effects.append(
                    CombatEffect(
                        x, y, "hit", color, damage
                    )
                )

                if agent is engine.john:
                    self.john_flash = 0.28

            self.previous_health[agent] = agent.health

    def add_attack(self, x, y, color="#ffe58b"):
        self.effects.append(
            CombatEffect(x, y, "attack", color)
        )

    def update(self, delta_time):
        for effect in self.effects:
            effect.update(delta_time)

        self.effects = [
            effect for effect in self.effects
            if effect.is_alive()
        ]

        self.john_flash = max(
            0.0,
            self.john_flash - delta_time
        )

    def draw(self, canvas, world_to_screen, scale):
        for effect in self.effects:
            progress = effect.get_progress()

            x, y = world_to_screen(
                effect.x, effect.y
            )

            radius = (
                5 + progress * 20
            ) * scale

            canvas.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                outline=effect.color,
                width=max(1, 3 * (1 - progress) * scale),
                tags="dynamic"
            )

            for particle in effect.particles:
                px, py = world_to_screen(
                    particle["x"],
                    particle["y"]
                )

                r = max(
                    0.5,
                    particle["radius"]
                    * (1 - progress)
                    * scale
                )

                canvas.create_oval(
                    px - r,
                    py - r,
                    px + r,
                    py + r,
                    fill=effect.color,
                    outline="",
                    tags="dynamic"
                )

            if effect.damage > 0:
                canvas.create_text(
                    x,
                    y - (25 + progress * 24) * scale,
                    text=f"-{int(effect.damage)}",
                    fill=effect.color,
                    font=(
                        "Consolas",
                        max(9, int(13 * scale)),
                        "bold"
                    ),
                    tags="dynamic"
                )

    def draw_screen_flash(self, canvas, width, height):
        if self.john_flash <= 0:
            return

        intensity = self.john_flash / 0.28

        border = max(3, int(12 * intensity))

        canvas.create_rectangle(
            border / 2,
            border / 2,
            width - border / 2,
            height - border / 2,
            outline="#ff3344",
            width=border,
            tags="ui"
        )
