
import random
import math

from config import CELL_SIZE


class ScenarioManager:

    def __init__(self, base_seed=1042):
        self.base_seed = base_seed
        self.run_number = 0
        self.current = None

        self.scenarios = [
            {
                "id": "standard_escape",
                "name": "STANDARD ESCAPE",
                "description": "Balanced escape with normal resources",
                "john": (11, 5),
                "t800": (12, 5),
                "sarah": (12, 7),
                "t1000": (11, 40),
                "health": 100,
                "energy": 100,
                "strategy": "balanced"
            },
            {
                "id": "enemy_ambush",
                "name": "ENEMY AMBUSH",
                "description": "Enemy positioned near the escape corridor",
                "john": (11, 5),
                "t800": (12, 5),
                "sarah": (12, 7),
                "t1000": (10, 19),
                "health": 100,
                "energy": 100,
                "strategy": "defensive"
            },
            {
                "id": "injured_escape",
                "name": "INJURED ESCAPE",
                "description": "John must balance treatment and survival",
                "john": (14, 8),
                "t800": (13, 9),
                "sarah": (14, 10),
                "t1000": (10, 30),
                "health": 38,
                "energy": 78,
                "strategy": "survival"
            },
            {
                "id": "energy_crisis",
                "name": "ENERGY CRISIS",
                "description": "Low energy forces resource-aware planning",
                "john": (11, 5),
                "t800": (12, 5),
                "sarah": (12, 7),
                "t1000": (11, 36),
                "health": 86,
                "energy": 24,
                "strategy": "resource"
            },
            {
                "id": "high_pressure",
                "name": "HIGH PRESSURE",
                "description": "An immediate threat forces tactical evasion",
                "john": (11, 12),
                "t800": (12, 12),
                "sarah": (11, 10),
                "t1000": (11, 22),
                "health": 74,
                "energy": 66,
                "strategy": "evasive"
            },
            {
                "id": "guardian_challenge",
                "name": "GUARDIAN CHALLENGE",
                "description": "The T-800 must intercept an approaching enemy",
                "john": (12, 9),
                "t800": (11, 16),
                "sarah": (12, 8),
                "t1000": (11, 27),
                "health": 82,
                "energy": 80,
                "strategy": "cooperative"
            }
        ]

        self.scenario_order = []
        self.reset_sequence()

    def reset_sequence(self):
        self.run_number = 0
        self.current = None
        self.scenario_order = []

    def get_scenario_names(self):
        return [
            scenario["name"]
            for scenario in self.scenarios
        ]

    def get_scenario(self, scenario_id):
        for scenario in self.scenarios:
            if (
                scenario["id"] == scenario_id
                or scenario["name"] == scenario_id
            ):
                return scenario.copy()

        return None

    def build_order(self, cycle):
        indices = list(range(len(self.scenarios)))

        rng = random.Random(
            self.base_seed + cycle * 7919
        )

        rng.shuffle(indices)

        if self.scenario_order:
            previous = self.scenario_order[-1]

            if indices[0] == previous:
                indices[0], indices[1] = (
                    indices[1],
                    indices[0]
                )

        self.scenario_order = indices

    def next_scenario(self):
        cycle_size = len(self.scenarios)

        position = (
            self.run_number % cycle_size
        )

        if position == 0:
            cycle = self.run_number // cycle_size
            self.build_order(cycle)

        index = self.scenario_order[position]

        self.run_number += 1

        seed = (
            self.base_seed
            + self.run_number * 997
        )

        scenario = self.scenarios[index].copy()

        scenario["seed"] = seed
        scenario["run_number"] = self.run_number

        self.current = scenario

        return scenario.copy()

    def load_scenario(self, scenario_id, seed=None):
        scenario = self.get_scenario(scenario_id)

        if scenario is None:
            raise ValueError(
                f"Unknown scenario: {scenario_id}"
            )

        self.run_number += 1

        if seed is None:
            seed = (
                self.base_seed
                + self.run_number * 997
            )

        scenario["seed"] = int(seed)
        scenario["run_number"] = self.run_number

        self.current = scenario

        return scenario.copy()

    def find_spawn_position(
        self,
        engine,
        desired,
        occupied,
        rng,
        variation=2
    ):
        row, col = desired
        candidates = []

        for radius in range(0, 7):
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    if max(abs(dr), abs(dc)) != radius:
                        continue

                    candidate = (
                        row + dr,
                        col + dc
                    )

                    if candidate in occupied:
                        continue

                    if not engine.environment.is_walkable(
                        *candidate
                    ):
                        continue

                    if engine.environment.get_tile(
                        *candidate
                    ) == "hazard":
                        continue

                    x, y = engine.grid_center(
                        *candidate
                    )

                    if not engine.movement.is_position_walkable(
                        x,
                        y
                    ):
                        continue

                    distance = math.hypot(
                        dr,
                        dc
                    )

                    preference = (
                        abs(dr) + abs(dc)
                        <= variation
                    )

                    score = (
                        distance
                        + (0 if preference else 10)
                        + rng.random() * 0.8
                    )

                    candidates.append(
                        (score, candidate)
                    )

            if candidates:
                break

        if not candidates:
            raise RuntimeError(
                f"No safe spawn point near {desired}"
            )

        candidates.sort(
            key=lambda item: item[0]
        )

        return candidates[0][1]

    def move_agent(
        self,
        engine,
        agent,
        position
    ):
        row, col = position

        x = (col + 0.5) * CELL_SIZE
        y = (row + 0.5) * CELL_SIZE

        if not engine.movement.set_position(
            agent,
            x,
            y
        ):
            raise RuntimeError(
                f"Failed to position {agent.name}"
            )

        if agent in engine.paths:
            engine.paths[agent] = []

        if agent in engine.destinations:
            engine.destinations[agent] = None

        if agent in engine.path_timers:
            engine.path_timers[agent] = 0.0

        if agent in engine.stuck_timers:
            engine.stuck_timers[agent] = 0.0

    def apply(self, engine, scenario=None):
        if scenario is None:
            scenario = self.current

        if scenario is None:
            scenario = self.next_scenario()

        rng = random.Random(
            scenario["seed"]
        )

        engine.random = random.Random(
            scenario["seed"]
        )

        occupied = set()

        placements = [
            ("john", engine.john),
            ("t800", engine.t800),
            ("sarah", engine.sarah),
            ("t1000", engine.t1000)
        ]

        for key, agent in placements:
            desired = scenario[key]

            position = self.find_spawn_position(
                engine,
                desired,
                occupied,
                rng
            )

            self.move_agent(
                engine,
                agent,
                position
            )

            occupied.add(position)

        engine.john.health = min(
            engine.john.max_health,
            scenario["health"]
        )

        engine.john.energy = min(
            engine.john.max_energy,
            scenario["energy"]
        )

        engine.john.safe_zone_reached = False

        engine.simulation_scenario = (
            scenario["id"]
        )

        engine.simulation_strategy = (
            scenario["strategy"]
        )

        engine.simulation_seed = (
            scenario["seed"]
        )

        engine.simulation_run = (
            scenario["run_number"]
        )

        engine.log_event(
            engine.john,
            "SCENARIO_LOADED",
            (
                f"{scenario['name']} "
                f"seed={scenario['seed']} "
                f"strategy={scenario['strategy']}"
            )
        )

        return self.get_status()

    def get_status(self):
        if self.current is None:
            return {
                "scenario": "NOT SELECTED",
                "run_number": 0,
                "seed": None,
                "strategy": None
            }

        return {
            "scenario": self.current["name"],
            "scenario_id": self.current["id"],
            "description": self.current[
                "description"
            ],
            "run_number": self.current[
                "run_number"
            ],
            "seed": self.current["seed"],
            "strategy": self.current[
                "strategy"
            ]
        }
