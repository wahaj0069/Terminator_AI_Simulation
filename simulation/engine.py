
import math
import random
from datetime import datetime

from config import CELL_SIZE, T800_DAMAGE, T1000_DAMAGE, POLICE_DAMAGE
from agents.john import JohnConnor
from agents.t800 import T800
from agents.t1000 import T1000
from agents.sarah import SarahConnor
from agents.police import PoliceOfficer
from ai.pathfinding import AStarPathfinder
from ai.decision_system import DecisionSystem
from ai.tactical_ai import TacticalAIMixin
from simulation.movement import MovementController
from simulation.energy_orbs import EnergyOrbManager
from simulation.sarah_shield import SarahShield
from simulation.ai_logger import AIDecisionLogger
from simulation.health_recovery import HealthRecoverySystem
from simulation.scenario_manager import ScenarioManager


class SimulationEngine(TacticalAIMixin):

    def __init__(self, environment):
        self.environment = environment
        self.pathfinder = AStarPathfinder(environment)
        self.decision_system = DecisionSystem(environment)
        self.movement = MovementController(environment)
        self.energy_orbs = EnergyOrbManager(environment)
        self.ai_logger = AIDecisionLogger()
        self.scenario_manager = ScenarioManager()

        self.agents = []
        self.police_officers = []
        self.john = None
        self.t800 = None
        self.t1000 = None
        self.sarah = None

        self.running = False
        self.paused = False
        self.finished = False
        self.player_controlled = True

        self.simulation_time = 0.0
        self.tick_count = 0
        self.speed_multiplier = 1.0
        self.result = None
        self.events = []

        self.simulation_scenario = None
        self.simulation_strategy = None
        self.simulation_seed = None
        self.simulation_run = 0

        self.path_interval = 0.55
        self.attack_interval = 1.0
        self.stuck_threshold = 0.45
        self.recovery_duration = 1.2

        self.energy_drain = 5.0
        self.exhausted_speed_multiplier = 0.45

        self.t800_follow_distance = 3.5
        self.sarah_follow_distance = 4.0
        self.t800_intercept_distance = 6.0
        self.sarah_defend_distance = 7.0

        self.t1000_attack_range = 1.3
        self.defender_attack_range = 1.8
        self.companion_rejoin_margin = 1.5

        self.random = random.Random(42)

        self.paths = {}
        self.destinations = {}
        self.path_timers = {}
        self.attack_timers = {}
        self.hazard_timers = {}
        self.patrol_indices = {}
        self.stuck_timers = {}
        self.last_positions = {}
        self.blocked_waypoints = {}
        self.recovery_timers = {}

        self.setup_agents()

        self.sarah_shield = SarahShield(self)
        self.health_recovery = HealthRecoverySystem(self)

        self.reset_john_strategy()

    def reset_john_strategy(self):
        self.john_plan = None
        self.john_path_mode = "safe"
        self.john_review_at = 0.0
        self.john_plan_started = 0.0

        self.john_scores = {}
        self.john_perception = {}

        self.john_last_health = self.john.health
        self.john_last_enemy_distance = math.inf

        self.john_strategy_history = []

    def setup_agents(self):
        self.john = JohnConnor(11, 5)
        self.t800 = T800(12, 5)
        self.t1000 = T1000(11, 40)
        self.sarah = SarahConnor(12, 7)

        self.police_officers = [
            PoliceOfficer(8, 38, 1),
            PoliceOfficer(14, 36, 2),
            PoliceOfficer(21, 9, 3)
        ]

        self.agents = [
            self.john,
            self.t800,
            self.t1000,
            self.sarah
        ] + self.police_officers

        self.t800.assign_protectee(self.john)
        self.t1000.assign_target(self.john)
        self.sarah.assign_john(self.john)

        routes = [
            [(8, 38), (11, 38), (11, 42), (8, 42)],
            [(14, 36), (18, 36), (18, 40), (14, 40)],
            [(21, 9), (23, 9), (23, 14), (21, 14)]
        ]

        for officer, route in zip(
            self.police_officers,
            routes
        ):
            officer.set_patrol_route(route)

        for agent in self.agents:
            if not self.environment.is_walkable(
                agent.row,
                agent.col
            ):
                nearest = (
                    self.pathfinder.find_nearest_walkable(
                        (agent.row, agent.col)
                    )
                )

                if nearest is not None:
                    agent.set_position(
                        nearest[0],
                        nearest[1],
                        self.environment
                    )

        self.paths = {
            agent: [] for agent in self.agents
        }

        self.destinations = {
            agent: None for agent in self.agents
        }

        self.path_timers = {
            agent: 0.0 for agent in self.agents
        }

        self.attack_timers = {
            agent: 0.0 for agent in self.agents
        }

        self.hazard_timers = {
            agent: 0.0 for agent in self.agents
        }

        self.stuck_timers = {
            agent: 0.0 for agent in self.agents
        }

        self.blocked_waypoints = {
            agent: None for agent in self.agents
        }

        self.recovery_timers = {
            agent: 0.0 for agent in self.agents
        }

        self.patrol_indices = {
            agent: 0 for agent in self.police_officers
        }

        self.movement.reset(self.agents)

        self.last_positions = {
            agent: self.movement.get_position(agent)
            for agent in self.agents
        }

    def log_decision(
        self,
        agent,
        decision,
        reason,
        target=None
    ):
        if agent is not None:
            self.ai_logger.log_decision(
                self.simulation_time,
                agent,
                decision,
                reason,
                self.get_agent_grid_position(agent),
                target
            )

    def log_event(
        self,
        agent,
        event,
        reason,
        target=None
    ):
        if agent is not None:
            self.ai_logger.log_event(
                self.simulation_time,
                agent,
                event,
                reason,
                self.get_agent_grid_position(agent),
                target
            )

    def apply_scenario(self, scenario):
        result = self.scenario_manager.apply(
            self,
            scenario
        )

        self.ai_logger.session_id = (
            datetime.now().strftime("%Y%m%d_%H%M%S")
            + f"_run{scenario['run_number']:04d}"
        )

        self.energy_orbs.random.seed(
            scenario["seed"] + 100
        )

        self.energy_orbs.reset()

        self.last_positions = {
            agent: self.movement.get_position(agent)
            for agent in self.agents
        }

        self.health_recovery.reset()
        self.reset_john_strategy()

        return result

    def apply_next_scenario(self):
        scenario = (
            self.scenario_manager.next_scenario()
        )

        return self.apply_scenario(scenario)

    def load_specific_scenario(
        self,
        scenario_id,
        seed=None
    ):
        self.reset()
        self.player_controlled = False

        scenario = (
            self.scenario_manager.load_scenario(
                scenario_id,
                seed
            )
        )

        return self.apply_scenario(scenario)

    def get_scenario_status(self):
        if self.simulation_scenario is None:
            return {
                "scenario": "STANDARD GAME",
                "scenario_id": None,
                "run_number": 0,
                "seed": None,
                "strategy": None
            }

        return self.scenario_manager.get_status()

    def start(self):
        if not self.finished:
            self.running = True
            self.paused = False

            self.log_event(
                self.john,
                "SIMULATION_START",
                "Simulation started"
            )

    def pause(self):
        if self.running:
            self.paused = True

    def resume(self):
        if not self.finished:
            self.paused = False
            self.running = True

    def toggle_pause(self):
        if self.paused:
            self.resume()
        else:
            self.pause()

    def reset(self):
        if self.ai_logger.decisions:
            self.export_ai_logs()

        self.running = False
        self.paused = False
        self.finished = False

        self.simulation_time = 0.0
        self.tick_count = 0
        self.result = None
        self.events = []

        self.simulation_scenario = None
        self.simulation_strategy = None
        self.simulation_seed = None
        self.simulation_run = 0

        self.random = random.Random(42)

        self.ai_logger.reset()
        self.setup_agents()
        self.energy_orbs.reset()
        self.sarah_shield.reset()
        self.health_recovery.reset()

        self.reset_john_strategy()

    def set_speed(self, speed):
        self.speed_multiplier = max(
            0.5,
            min(3.0, float(speed))
        )

    def set_player_controlled(self, controlled):
        self.player_controlled = bool(controlled)

        if (
            not self.player_controlled
            and self.simulation_scenario is None
        ):
            self.apply_next_scenario()

    def get_pixel_position(self, agent):
        return self.movement.get_position(agent)

    def get_visual_position(self, agent):
        return self.get_pixel_position(agent)

    def grid_center(self, row, col):
        return (
            (col + 0.5) * CELL_SIZE,
            (row + 0.5) * CELL_SIZE
        )

    def distance(self, first, second):
        x1, y1 = self.get_pixel_position(first)
        x2, y2 = self.get_pixel_position(second)

        return math.hypot(
            x2 - x1,
            y2 - y1
        ) / CELL_SIZE

    def can_move_agent(self, agent, row, col):
        return self.environment.is_walkable(
            row,
            col
        )

    def get_agent_grid_position(self, agent):
        return self.movement.get_grid_position(
            agent
        )

    def move_player(self, keys, delta_time):
        if (
            not self.running
            or self.paused
            or self.finished
            or not self.player_controlled
            or not self.john.alive
        ):
            return False

        dt = min(
            delta_time * self.speed_multiplier,
            0.1
        )

        old_x, old_y = self.get_pixel_position(
            self.john
        )

        original_speed = self.john.speed

        if self.john.energy <= 0:
            self.john.speed *= (
                self.exhausted_speed_multiplier
            )

        moved = self.movement.move_player(
            self.john,
            keys,
            dt
        )

        self.john.speed = original_speed

        new_x, new_y = self.get_pixel_position(
            self.john
        )

        distance_moved = math.hypot(
            new_x - old_x,
            new_y - old_y
        )

        if distance_moved > 0.01:
            self.john.energy = max(
                0.0,
                self.john.energy
                - self.energy_drain * dt
            )

            if self.john.energy <= 0:
                self.john.set_state("exhausted")
            else:
                self.john.set_state("running")
        else:
            self.john.set_state("idle")

        self.john.check_safe_zone(
            self.environment
        )

        return moved

    def nearest_orb_destination(self, agent):
        active = [
            orb
            for orb in self.energy_orbs.orbs
            if orb.active
        ]

        if not active:
            return None

        ax, ay = self.get_pixel_position(agent)

        nearest = min(
            active,
            key=lambda orb: math.hypot(
                orb.x - ax,
                orb.y - ay
            )
        )

        return (
            int(nearest.y // CELL_SIZE),
            int(nearest.x // CELL_SIZE)
        )

    def get_safe_zone_destination(self):
        location = self.environment.get_location(
            "Safe Zone"
        )

        if isinstance(location, dict):
            position = location.get("position")

            if position is not None:
                return tuple(position)

        if (
            isinstance(location, tuple)
            and len(location) == 2
        ):
            return location

        return 18, 45

    def find_follow_position(
        self,
        follower,
        leader,
        preferred_distance
    ):
        fx, fy = self.get_pixel_position(follower)
        lx, ly = self.get_pixel_position(leader)

        dx = fx - lx
        dy = fy - ly
        length = math.hypot(dx, dy)

        if length < 0.01:
            dx = 1.0
            dy = 0.0
            length = 1.0

        target_x = (
            lx
            + dx / length
            * preferred_distance
            * CELL_SIZE
        )

        target_y = (
            ly
            + dy / length
            * preferred_distance
            * CELL_SIZE
        )

        cell = (
            int(target_y // CELL_SIZE),
            int(target_x // CELL_SIZE)
        )

        if self.environment.is_walkable(*cell):
            return cell

        return self.pathfinder.find_nearest_walkable(
            cell
        )

    def get_sarah_defense_destination(self):
        jx, jy = self.get_pixel_position(self.john)
        tx, ty = self.get_pixel_position(self.t1000)

        dx = tx - jx
        dy = ty - jy
        length = math.hypot(dx, dy)

        if length < 0.01:
            return self.get_agent_grid_position(
                self.sarah
            )

        target_x = (
            jx + dx / length * CELL_SIZE * 2.3
        )

        target_y = (
            jy + dy / length * CELL_SIZE * 2.3
        )

        cell = (
            int(target_y // CELL_SIZE),
            int(target_x // CELL_SIZE)
        )

        if self.environment.is_walkable(*cell):
            return cell

        return self.pathfinder.find_nearest_walkable(
            cell
        )

    def should_john_seek_hospital(self):
        if (
            self.player_controlled
            or not self.john.alive
        ):
            return False

        hospital = (
            self.health_recovery.get_hospital_position()
        )

        if hospital is None:
            return False

        if self.health_recovery.healing:
            return True

        return (
            self.john.health
            <= self.health_recovery.heal_threshold
        )

    def _john_observation(self):
        john_cell = self.get_agent_grid_position(
            self.john
        )

        safe_cell = self.get_safe_zone_destination()

        enemy_distance = (
            self.tactical_threat_distance()
        )

        guardian_distance = (
            self.tactical_distance(
                self.john,
                self.t800
            )
            if self.t800.alive
            else math.inf
        )

        hospital = (
            self.health_recovery.get_hospital_position()
        )

        moving_closer = (
            self.t1000.alive
            and enemy_distance
            < self.john_last_enemy_distance - 0.6
        )

        return {
            "position": john_cell,
            "safe": tuple(safe_cell),
            "hospital": hospital,
            "health": self.john.health,
            "energy": self.john.energy,
            "health_ratio": (
                self.john.health
                / max(1, self.john.max_health)
            ),
            "energy_ratio": (
                self.john.energy
                / max(1, self.john.max_energy)
            ),
            "enemy_distance": enemy_distance,
            "enemy_alive": self.t1000.alive,
            "enemy_approaching": moving_closer,
            "guardian_distance": guardian_distance,
            "guardian_alive": self.t800.alive,
            "sarah_alive": self.sarah.alive,
            "profile": (
                self.simulation_strategy or "balanced"
            ),
            "medical_active": (
                self.health_recovery.healing
            )
        }

    def _route_data(
        self,
        start,
        target,
        safe=True
    ):
        if target is None:
            return None

        target = tuple(target)

        if not self.environment.is_walkable(*target):
            return None

        if start == target:
            return {
                "steps": 0,
                "danger": 0.0,
                "path": []
            }

        if safe:
            path = self.tactical_safe_path(
                start,
                target
            )
        else:
            path = self.pathfinder.find_path(
                start,
                target
            )

        if not path:
            return None

        danger = sum(
            self.tactical_cell_risk(tuple(cell))
            for cell in path
        )

        return {
            "steps": len(path),
            "danger": danger,
            "path": path
        }

    def _guardian_cover(self, observation):
        if (
            not self.t800.alive
            or not self.t1000.alive
        ):
            return None

        gr, gc = self.get_agent_grid_position(
            self.t800
        )

        er, ec = self.get_agent_grid_position(
            self.t1000
        )

        dr = gr - er
        dc = gc - ec

        length = max(
            1.0,
            math.hypot(dr, dc)
        )

        targets = []

        for distance in (2, 3, 1):
            cell = (
                gr + round(
                    dr / length * distance
                ),
                gc + round(
                    dc / length * distance
                )
            )

            if (
                self.environment.is_walkable(*cell)
                and self.environment.get_tile(*cell)
                != "hazard"
            ):
                targets.append(cell)

        return min(
            targets,
            key=lambda cell: math.dist(
                observation["position"],
                cell
            ),
            default=None
        )

    def _retreat_destination(self, observation):
        if (
            not self.t1000.alive
            or observation["enemy_distance"] > 12
        ):
            return None

        jr, jc = observation["position"]

        er, ec = self.get_agent_grid_position(
            self.t1000
        )

        sr, sc = observation["safe"]

        candidates = []

        for dr in range(-6, 7):
            for dc in range(-6, 7):
                total_distance = abs(dr) + abs(dc)

                if (
                    total_distance < 3
                    or total_distance > 8
                ):
                    continue

                candidate = (
                    jr + dr,
                    jc + dc
                )

                if not self.environment.is_walkable(
                    *candidate
                ):
                    continue

                if self.environment.get_tile(
                    *candidate
                ) == "hazard":
                    continue

                enemy_gap = math.dist(
                    candidate,
                    (er, ec)
                )

                current_gap = (
                    observation["enemy_distance"]
                )

                if enemy_gap <= current_gap + 1.0:
                    continue

                score = (
                    enemy_gap * 3
                    - math.dist(
                        candidate,
                        (sr, sc)
                    ) * 0.45
                )

                score -= (
                    self.tactical_cell_risk(
                        candidate
                    ) * 1.5
                )

                candidates.append(
                    (score, candidate)
                )

        candidates.sort(reverse=True)

        for _, target in candidates[:6]:
            if self._route_data(
                observation["position"],
                target
            ) is not None:
                return target

        return None

    def _profile_bonus(self, action, profile):
        bonuses = {
            "balanced": {},

            "defensive": {
                "SAFE_ESCAPE": 12,
                "RETREAT": 11,
                "REGROUP": 12,
                "FAST_ESCAPE": -9
            },

            "survival": {
                "MEDICAL": 14,
                "HEAL": 16,
                "SAFE_ESCAPE": 4
            },

            "resource": {
                "ENERGY": 16,
                "FAST_ESCAPE": -4
            },

            "evasive": {
                "RETREAT": 16,
                "SAFE_ESCAPE": 10,
                "FAST_ESCAPE": -12
            },

            "cooperative": {
                "REGROUP": 20,
                "SAFE_ESCAPE": 5
            }
        }

        return bonuses.get(
            profile,
            {}
        ).get(
            action,
            0
        )

    def _john_options(self, observation):
        start = observation["position"]
        safe_goal = observation["safe"]

        health_need = (
            100.0
            * (1.0 - observation["health_ratio"])
        )

        energy_need = (
            100.0
            * (1.0 - observation["energy_ratio"])
        )

        enemy_gap = observation["enemy_distance"]

        threat = (
            max(
                0.0,
                (13.0 - enemy_gap) / 13.0
            )
            if observation["enemy_alive"]
            else 0.0
        )

        approaching = (
            1.0
            if observation["enemy_approaching"]
            else 0.0
        )

        profile = observation["profile"]

        options = []

        def offer(
            action,
            target,
            score,
            mode="safe",
            info="",
            route=None
        ):
            if (
                route is None
                and target is not None
            ):
                route = self._route_data(
                    start,
                    target,
                    mode == "safe"
                )

            if (
                target is not None
                and route is None
            ):
                return

            cost = 0.0

            if route is not None:
                cost = (
                    route["steps"] * 0.49
                    + route["danger"] * 0.43
                )

            final = (
                score
                - cost
                + self._profile_bonus(
                    action,
                    profile
                )
            )

            options.append({
                "action": action,
                "destination": target,
                "mode": mode,
                "score": round(final, 2),
                "reason": info,
                "length": (
                    route["steps"]
                    if route is not None
                    else 0
                ),
                "danger": (
                    round(route["danger"], 1)
                    if route is not None
                    else 0
                )
            })

        safe_route = self._route_data(
            start,
            safe_goal,
            True
        )

        direct_route = self._route_data(
            start,
            safe_goal,
            False
        )

        if safe_route is not None:
            offer(
                "SAFE_ESCAPE",
                safe_goal,
                (
                    86
                    + 15 * threat
                    + 0.11 * health_need
                    - 0.12 * energy_need
                ),
                "safe",
                "Risk-aware A* towards safe zone",
                safe_route
            )

        if direct_route is not None:
            offer(
                "FAST_ESCAPE",
                safe_goal,
                (
                    92
                    - 20 * threat
                    - 0.15 * health_need
                    + 0.14 * energy_need
                ),
                "fast",
                "Shortest A* route with evaluated danger",
                direct_route
            )

        hospital = observation["hospital"]

        if (
            hospital is not None
            and self.john.health
            < self.john.max_health
        ):
            if self.health_recovery.is_at_hospital(
                self.john
            ):
                if (
                    self.health_recovery.healing
                    or self.health_recovery.cooldown <= 0
                ):
                    offer(
                        "HEAL",
                        None,
                        (
                            68
                            + 0.64 * health_need
                            - 58 * threat
                            - 12 * approaching
                        ),
                        "safe",
                        "Remain on the medical zone for gradual treatment"
                    )

            elif (
                self.health_recovery.cooldown <= 0
                and self.john.health < 85
            ):
                route = self._route_data(
                    start,
                    hospital,
                    True
                )

                if route is not None:
                    offer(
                        "MEDICAL",
                        hospital,
                        (
                            39
                            + 0.86 * health_need
                            - 45 * threat
                            - 8 * approaching
                        ),
                        "safe",
                        "Health deficit outweighs travel and threat risk",
                        route
                    )

        if energy_need >= 17:
            orb_list = [
                orb
                for orb in self.energy_orbs.orbs
                if orb.active
            ]

            john_x, john_y = (
                self.get_pixel_position(
                    self.john
                )
            )

            orb_list.sort(
                key=lambda orb: math.hypot(
                    orb.x - john_x,
                    orb.y - john_y
                )
            )

            for orb in orb_list[:4]:
                target = (
                    int(orb.y // CELL_SIZE),
                    int(orb.x // CELL_SIZE)
                )

                route = self._route_data(
                    start,
                    target,
                    True
                )

                if route is not None:
                    offer(
                        "ENERGY",
                        target,
                        (
                            30
                            + 0.75 * energy_need
                            - 28 * threat
                        ),
                        "safe",
                        "Energy reserve insufficient for reliable escape",
                        route
                    )

        if (
            observation["enemy_alive"]
            and enemy_gap < 11
        ):
            if observation["guardian_alive"]:
                target = self._guardian_cover(
                    observation
                )

                if target is not None:
                    route = self._route_data(
                        start,
                        target,
                        True
                    )

                    if route is not None:
                        offer(
                            "REGROUP",
                            target,
                            (
                                38
                                + 42 * threat
                                + 0.20 * health_need
                                - 0.40
                                * observation[
                                    "guardian_distance"
                                ]
                            ),
                            "safe",
                            "Use T-800 as cover against approaching T-1000",
                            route
                        )

            target = self._retreat_destination(
                observation
            )

            if target is not None:
                route = self._route_data(
                    start,
                    target,
                    True
                )

                if route is not None:
                    offer(
                        "RETREAT",
                        target,
                        (
                            37
                            + 40 * threat
                            + 0.15 * health_need
                            + 7 * approaching
                        ),
                        "safe",
                        "Create separation from T-1000",
                        route
                    )

        return options

    def _choose_john_plan(self):
        now = self.simulation_time

        if (
            self.john_plan is not None
            and now < self.john_review_at
        ):
            health_stable = (
                self.john.health
                >= self.john_last_health - 0.1
            )

            enemy_distance = (
                self.tactical_threat_distance()
            )

            enemy_not_closing_fast = (
                enemy_distance
                >= self.john_last_enemy_distance - 1.5
            )

            if (
                health_stable
                and enemy_not_closing_fast
            ):
                return self.john_plan

        observation = self._john_observation()

        candidates = self._john_options(
            observation
        )

        candidates.sort(
            key=lambda option: option["score"],
            reverse=True
        )

        self.john_perception = observation

        scores = {}

        for candidate in candidates:
            action = candidate["action"]

            scores[action] = max(
                candidate["score"],
                scores.get(action, -math.inf)
            )

        self.john_scores = scores

        if candidates:
            winner = candidates[0]

        else:
            winner = {
                "action": "SAFE_ESCAPE",
                "destination": observation["safe"],
                "mode": "safe",
                "score": 0.0,
                "reason": "Fallback to safety",
                "length": 0,
                "danger": 0.0
            }

        previous = self.john_plan

        if previous is not None:
            same = next(
                (
                    option
                    for option in candidates
                    if (
                        option["action"]
                        == previous["action"]
                        and option["destination"]
                        == previous["destination"]
                    )
                ),
                None
            )

            urgent = (
                observation["health"]
                < self.john_last_health - 0.1
            )

            urgent = urgent or (
                observation["enemy_distance"] < 4
                and previous["action"] in (
                    "HEAL",
                    "MEDICAL",
                    "ENERGY"
                )
            )

            if (
                same is not None
                and not urgent
                and winner["score"]
                < same["score"] + 7.5
            ):
                winner = same

        changed = (
            previous is None
            or previous["action"]
            != winner["action"]
            or previous["destination"]
            != winner["destination"]
            or previous["mode"]
            != winner["mode"]
        )

        self.john_plan = winner
        self.john_path_mode = winner["mode"]
        self.john_review_at = now + 0.72

        self.john_last_health = self.john.health
        self.john_last_enemy_distance = (
            observation["enemy_distance"]
        )

        if changed:
            self.john_plan_started = now

            self.path_timers[self.john] = (
                self.path_interval
            )

            self.paths[self.john] = []

            reason = (
                f"{winner['reason']}; "
                f"utility={winner['score']:.1f}; "
                f"HP={self.john.health:.0f}; "
                f"energy={self.john.energy:.0f}; "
                f"enemy="
                f"{observation['enemy_distance']:.1f}; "
                f"route={winner['length']} cells; "
                f"risk={winner['danger']:.1f}"
            )

            self.log_decision(
                self.john,
                winner["action"],
                reason,
                winner["destination"]
            )

            self.john_strategy_history.append({
                "time": round(now, 2),
                "action": winner["action"],
                "score": winner["score"],
                "destination": winner["destination"],
                "health": round(
                    self.john.health,
                    1
                ),
                "energy": round(
                    self.john.energy,
                    1
                ),
                "enemy_distance": round(
                    observation["enemy_distance"],
                    2
                )
            })

        return winner

    def choose_destination(self, agent):
        if agent is self.john:
            if self.player_controlled:
                return None

            plan = self._choose_john_plan()

            states = {
                "SAFE_ESCAPE": "escaping",
                "FAST_ESCAPE": "sprinting_to_safety",
                "MEDICAL": "seeking_medical_help",
                "HEAL": "healing",
                "ENERGY": "seeking_energy",
                "REGROUP": "regrouping",
                "RETREAT": "evading"
            }

            self.john.set_state(
                states.get(
                    plan["action"],
                    "escaping"
                )
            )

            return plan["destination"]

        if agent is self.t800:
            if (
                self.t1000.alive
                and self.john.alive
            ):
                gap = (
                    self.tactical_threat_distance()
                )

                if gap <= 8:
                    target = (
                        self.get_agent_grid_position(
                            self.t1000
                        )
                    )

                    self.t800.set_state(
                        "intercepting"
                    )

                    self.log_decision(
                        self.t800,
                        "INTERCEPT",
                        "Intercepting T-1000 before it reaches John",
                        target
                    )

                    return target

                target = (
                    self.tactical_position_towards(
                        self.john,
                        self.t1000,
                        2.0
                    )
                )

                if target is not None:
                    if (
                        self.get_agent_grid_position(
                            self.t800
                        ) == target
                    ):
                        self.t800.set_state(
                            "guarding"
                        )
                        return None

                    self.t800.set_state(
                        "positioning"
                    )

                    self.log_decision(
                        self.t800,
                        "PROTECTIVE_POSITION",
                        "Taking position between John and T-1000",
                        target
                    )

                    return target

            target = self.find_follow_position(
                self.t800,
                self.john,
                self.t800_follow_distance
            )

            self.log_decision(
                self.t800,
                "GUARD",
                "Following John",
                target
            )

            return target

        if agent is self.sarah:
            if (
                self.t1000.alive
                and self.john.alive
            ):
                gap = (
                    self.tactical_threat_distance()
                )

                if gap <= 6:
                    target = (
                        self.get_sarah_defense_destination()
                    )

                    self.sarah.set_state(
                        "defending"
                    )

                    self.log_decision(
                        self.sarah,
                        "DEFEND",
                        "Taking a defensive position near John",
                        target
                    )

                    return target

                target = (
                    self.tactical_position_towards(
                        self.john,
                        self.t1000,
                        1.0
                    )
                )

                if target is not None:
                    if (
                        self.get_agent_grid_position(
                            self.sarah
                        ) == target
                    ):
                        self.sarah.set_state(
                            "supporting"
                        )
                        return None

                    self.sarah.set_state(
                        "supporting"
                    )

                    self.log_decision(
                        self.sarah,
                        "SUPPORT_POSITION",
                        "Covering approach towards John",
                        target
                    )

                    return target

            target = self.find_follow_position(
                self.sarah,
                self.john,
                self.sarah_follow_distance
            )

            self.log_decision(
                self.sarah,
                "FOLLOW",
                "Rejoining John",
                target
            )

            return target

        if agent is self.t1000:
            target = self.get_agent_grid_position(
                self.john
            )

            self.log_decision(
                self.t1000,
                "PURSUE",
                "Tracking John's current position",
                target
            )

            return target

        if agent in self.police_officers:
            if (
                self.t1000.alive
                and self.distance(
                    agent,
                    self.t1000
                ) <= agent.vision
            ):
                target = (
                    self.get_agent_grid_position(
                        self.t1000
                    )
                )

                self.log_decision(
                    agent,
                    "ENGAGE",
                    "T-1000 within detection range",
                    target
                )

                return target

            route = getattr(
                agent,
                "patrol_points",
                []
            )

            if not route:
                self.log_decision(
                    agent,
                    "IDLE",
                    "No patrol route available"
                )

                return None

            index = (
                self.patrol_indices.get(
                    agent,
                    0
                ) % len(route)
            )

            target = route[index]

            if (
                self.get_agent_grid_position(agent)
                == target
            ):
                index = (
                    index + 1
                ) % len(route)

                self.patrol_indices[agent] = index
                target = route[index]

            self.log_decision(
                agent,
                "PATROL",
                "Following assigned patrol route",
                target
            )

            return target

        return None

    def calculate_path(self, agent, destination):
        if destination is None:
            self.paths[agent] = []
            self.destinations[agent] = None
            return

        start = self.get_agent_grid_position(
            agent
        )

        goal = tuple(destination)

        if not self.environment.is_walkable(*goal):
            goal = (
                self.pathfinder.find_nearest_walkable(
                    goal
                )
            )

        if goal is None:
            self.paths[agent] = []
            self.destinations[agent] = None

            self.log_event(
                agent,
                "PATH_FAILED",
                "No walkable destination",
                destination
            )

            return

        if (
            agent is self.john
            and not self.player_controlled
            and self.john_path_mode == "safe"
        ):
            path = self.tactical_safe_path(
                start,
                goal
            )
        else:
            path = self.pathfinder.find_path(
                start,
                goal
            )

        self.paths[agent] = list(path or [])
        self.destinations[agent] = destination

        if not path and start != goal:
            self.log_event(
                agent,
                "PATH_FAILED",
                "A* could not find a route",
                destination
            )

    def waypoint_reachable(
        self,
        agent,
        row,
        col
    ):
        if not self.environment.is_walkable(
            row,
            col
        ):
            return False

        x, y = self.grid_center(row, col)

        return self.movement.is_position_walkable(
            x,
            y
        )

    def find_recovery_path(
        self,
        agent,
        destination
    ):
        start = self.get_agent_grid_position(
            agent
        )

        if destination is None:
            return []

        goal = tuple(destination)

        if not self.environment.is_walkable(*goal):
            goal = (
                self.pathfinder.find_nearest_walkable(
                    goal
                )
            )

        if goal is None:
            return []

        blocked = self.blocked_waypoints.get(
            agent
        )

        candidates = []
        row, col = start

        for dr, dc in (
            (0, 1),
            (0, -1),
            (1, 0),
            (-1, 0)
        ):
            neighbor = (
                row + dr,
                col + dc
            )

            if neighbor == blocked:
                continue

            if not self.waypoint_reachable(
                agent,
                *neighbor
            ):
                continue

            x, y = self.grid_center(
                *neighbor
            )

            if (
                agent is self.t1000
                and self.sarah_shield.active
                and self.sarah_shield.contains_point(
                    x,
                    y
                )
            ):
                continue

            if (
                agent is self.john
                and not self.player_controlled
                and self.john_path_mode == "safe"
            ):
                onward = self.tactical_safe_path(
                    neighbor,
                    goal
                )
            else:
                onward = self.pathfinder.find_path(
                    neighbor,
                    goal
                )

            if (
                not onward
                and neighbor != goal
            ):
                continue

            candidates.append(
                [neighbor] + list(onward)
            )

        if not candidates:
            return []

        candidates.sort(
            key=lambda path: (
                len(path)
                + (
                    sum(
                        self.tactical_cell_risk(cell)
                        for cell in path
                    ) * 0.25
                    if (
                        agent is self.john
                        and self.john_path_mode == "safe"
                    )
                    else 0
                ),
                self.random.random()
            )
        )

        return candidates[0]

    def recover_stuck_agent(
        self,
        agent,
        destination
    ):
        path = self.paths.get(
            agent,
            []
        )

        if path:
            self.blocked_waypoints[agent] = (
                path[0]
            )

        blocked = self.blocked_waypoints.get(
            agent
        )

        self.log_event(
            agent,
            "OBSTACLE_DETECTED",
            "Agent unable to advance towards waypoint",
            blocked
        )

        alternative = self.find_recovery_path(
            agent,
            destination
        )

        if alternative:
            self.paths[agent] = alternative

            self.log_event(
                agent,
                "REPLAN",
                "Alternative route selected",
                alternative[0]
            )

        else:
            self.calculate_path(
                agent,
                destination
            )

            self.log_event(
                agent,
                "REPLAN_ATTEMPT",
                "Retrying A* after movement blockage",
                destination
            )

        self.stuck_timers[agent] = 0.0

        self.recovery_timers[agent] = (
            self.recovery_duration
        )

        self.path_timers[agent] = 0.0

    def move_t1000_with_shield(
        self,
        target_x,
        target_y,
        delta_time
    ):
        old_x, old_y = self.get_pixel_position(
            self.t1000
        )

        moved = self.movement.move_towards(
            self.t1000,
            target_x,
            target_y,
            delta_time,
            stopping_distance=2.0
        )

        new_x, new_y = self.get_pixel_position(
            self.t1000
        )

        if not self.sarah_shield.active:
            return moved

        if self.sarah_shield.blocks_enemy_movement(
            old_x,
            old_y,
            new_x,
            new_y
        ):
            self.movement.set_position(
                self.t1000,
                old_x,
                old_y
            )

            self.log_decision(
                self.t1000,
                "SHIELD_BLOCKED",
                "Sarah's shield prevents forward movement",
                self.get_agent_grid_position(
                    self.john
                )
            )

            return False

        return moved

    def update_ai_movement(self, delta_time):
        for agent in self.agents:
            if not agent.alive:
                continue

            if (
                agent is self.john
                and self.player_controlled
            ):
                continue

            self.path_timers[agent] += delta_time

            self.recovery_timers[agent] = max(
                0.0,
                self.recovery_timers[agent]
                - delta_time
            )

            destination = self.choose_destination(
                agent
            )

            if destination is None:
                self.paths[agent] = []
                self.destinations[agent] = None

                self.stuck_timers[agent] = 0.0
                self.movement.stop(agent)

                continue

            should_recalculate = (
                destination
                != self.destinations.get(agent)
                or (
                    self.path_timers[agent]
                    >= self.path_interval
                    and self.recovery_timers[agent]
                    <= 0
                )
                or not self.paths.get(agent)
            )

            if should_recalculate:
                self.calculate_path(
                    agent,
                    destination
                )

                self.path_timers[agent] = 0.0

            path = self.paths.get(agent, [])

            if not path:
                self.movement.stop(agent)
                continue

            current_x, current_y = (
                self.get_pixel_position(agent)
            )

            while path:
                row, col = path[0]

                target_x, target_y = (
                    self.grid_center(row, col)
                )

                distance_to_waypoint = (
                    math.hypot(
                        target_x - current_x,
                        target_y - current_y
                    )
                )

                if distance_to_waypoint > 4:
                    break

                path.pop(0)

                self.stuck_timers[agent] = 0.0
                self.blocked_waypoints[agent] = None

            if not path:
                self.movement.stop(agent)
                continue

            row, col = path[0]

            if not self.waypoint_reachable(
                agent,
                row,
                col
            ):
                self.recover_stuck_agent(
                    agent,
                    destination
                )
                continue

            target_x, target_y = self.grid_center(
                row,
                col
            )

            old_x, old_y = (
                self.get_pixel_position(agent)
            )

            original_speed = agent.speed

            if (
                agent is self.john
                and agent.energy <= 0
            ):
                agent.speed *= (
                    self.exhausted_speed_multiplier
                )

            if agent is self.t1000:
                self.move_t1000_with_shield(
                    target_x,
                    target_y,
                    delta_time
                )
            else:
                self.movement.move_towards(
                    agent,
                    target_x,
                    target_y,
                    delta_time,
                    stopping_distance=2.0
                )

            agent.speed = original_speed

            new_x, new_y = (
                self.get_pixel_position(agent)
            )

            moved_distance = math.hypot(
                new_x - old_x,
                new_y - old_y
            )

            if moved_distance < 0.3:
                self.stuck_timers[agent] += (
                    delta_time
                )
            else:
                self.stuck_timers[agent] = max(
                    0.0,
                    self.stuck_timers[agent]
                    - delta_time * 2
                )

            self.last_positions[agent] = (
                new_x,
                new_y
            )

            if (
                self.stuck_timers[agent]
                >= self.stuck_threshold
                and self.recovery_timers[agent]
                <= 0
            ):
                self.recover_stuck_agent(
                    agent,
                    destination
                )

    def attempt_attack(
        self,
        attacker,
        target,
        damage,
        attack_range
    ):
        if (
            not attacker.alive
            or not target.alive
        ):
            return False

        if self.attack_timers[attacker] > 0:
            return False

        if (
            self.distance(attacker, target)
            > attack_range
        ):
            return False

        if (
            attacker is self.t1000
            and self.sarah_shield.active
            and self.sarah_shield.contains_point(
                *self.get_pixel_position(target)
            )
        ):
            self.log_event(
                self.t1000,
                "ATTACK_BLOCKED",
                "Sarah's shield protected target",
                target.name
            )

            return False

        previous_health = target.health

        target.take_damage(damage)

        actual_damage = max(
            0,
            previous_health - target.health
        )

        self.attack_timers[attacker] = (
            self.attack_interval
        )

        self.events.append(
            f"{attacker.name} attacked {target.name}"
        )

        self.log_event(
            attacker,
            "ATTACK",
            f"Dealt {actual_damage} damage",
            target.name
        )

        if not target.alive:
            self.log_event(
                target,
                "ELIMINATED",
                f"Defeated by {attacker.name}",
                attacker.name
            )

        return True

    def update_combat(self, delta_time):
        for agent in self.agents:
            self.attack_timers[agent] = max(
                0.0,
                self.attack_timers[agent]
                - delta_time
            )

        if not self.t1000.alive:
            return

        if self.t800.alive:
            self.attempt_attack(
                self.t800,
                self.t1000,
                T800_DAMAGE,
                self.defender_attack_range
            )

        if self.sarah.alive:
            self.attempt_attack(
                self.sarah,
                self.t1000,
                7,
                2.3
            )

        for officer in self.police_officers:
            if officer.alive:
                self.attempt_attack(
                    officer,
                    self.t1000,
                    POLICE_DAMAGE,
                    2.0
                )

        if not self.john.alive:
            return

        if self.attempt_attack(
            self.t1000,
            self.john,
            T1000_DAMAGE,
            self.t1000_attack_range
        ):
            return

        defenders = [
            agent
            for agent in (
                [self.t800, self.sarah]
                + self.police_officers
            )
            if agent.alive
        ]

        defenders.sort(
            key=lambda agent: self.distance(
                self.t1000,
                agent
            )
        )

        for defender in defenders:
            if self.attempt_attack(
                self.t1000,
                defender,
                T1000_DAMAGE,
                self.t1000_attack_range
            ):
                break

    def update_hazards(self, delta_time):
        for agent in self.agents:
            if not agent.alive:
                continue

            self.hazard_timers[agent] = max(
                0.0,
                self.hazard_timers[agent]
                - delta_time
            )

            row, col = (
                self.get_agent_grid_position(agent)
            )

            if (
                self.environment.get_tile(
                    row,
                    col
                ) == "hazard"
                and self.hazard_timers[agent] <= 0
            ):
                previous_health = agent.health

                agent.take_damage(4)

                self.hazard_timers[agent] = 1.5

                self.log_event(
                    agent,
                    "HAZARD_DAMAGE",
                    f"Lost {previous_health - agent.health} health",
                    (row, col)
                )

    def update_energy_orbs(self, delta_time):
        self.energy_orbs.update(delta_time)

        if not self.john.alive:
            return

        x, y = self.get_pixel_position(
            self.john
        )

        collected = self.energy_orbs.collect_near(
            x,
            y,
            self.john
        )

        for orb in collected:
            self.events.append(
                "John collected an energy orb"
            )

            self.log_event(
                self.john,
                "ENERGY_COLLECTED",
                f"Restored {orb.get('energy_gained', 0)} energy",
                orb.get("orb_id")
            )

    def update_ai_john_energy(self, delta_time):
        if (
            self.player_controlled
            or not self.john.alive
        ):
            return

        if self.movement.is_moving(self.john):
            self.john.energy = max(
                0.0,
                self.john.energy
                - self.energy_drain * delta_time
            )

    def check_result(self):
        if self.finished:
            return

        if not self.john.alive:
            self.finish("T-1000 Victory")

        elif not self.t1000.alive:
            self.finish("Resistance Victory")

        elif self.john.safe_zone_reached:
            self.finish("John Reached Safe Zone")

    def finish(self, result):
        self.finished = True
        self.running = False
        self.result = result

        self.events.append(result)

        self.log_event(
            self.john,
            "SIMULATION_END",
            result
        )

        filepath = self.export_ai_logs()

        print(
            "AI Decision Logs Saved:",
            filepath
        )

    def update(self, delta_time):
        if (
            not self.running
            or self.paused
            or self.finished
        ):
            return

        dt = min(
            delta_time * self.speed_multiplier,
            0.1
        )

        self.simulation_time += dt
        self.tick_count += 1

        was_shield_active = (
            self.sarah_shield.active
        )

        self.sarah_shield.update(dt)

        if (
            not was_shield_active
            and self.sarah_shield.active
        ):
            self.log_event(
                self.sarah,
                "SHIELD_ACTIVATED",
                "Automatic protection triggered"
            )

        if (
            was_shield_active
            and not self.sarah_shield.active
        ):
            self.log_event(
                self.sarah,
                "SHIELD_EXPIRED",
                "Shield duration completed"
            )

        self.update_ai_movement(dt)
        self.update_ai_john_energy(dt)
        self.update_energy_orbs(dt)

        self.health_recovery.update(dt)

        self.update_combat(dt)
        self.update_hazards(dt)

        self.john.update_survival_time(dt)

        if not self.player_controlled:
            self.john.check_safe_zone(
                self.environment
            )

        self.check_result()

    def export_ai_logs(
        self,
        folder="experiment_results"
    ):
        return self.ai_logger.export_csv(folder)

    def get_ai_logs(self, count=10):
        return (
            self.ai_logger.get_recent_decisions(
                count
            )
        )

    def get_agent(self, agent_type):
        for agent in self.agents:
            if agent.agent_type == agent_type:
                return agent

        return None

    def get_alive_agents(self):
        return [
            agent
            for agent in self.agents
            if agent.alive
        ]

    def get_recent_events(self, count=8):
        return self.events[-count:]

    def get_statistics(self):
        current = self.john_plan or {}
        observation = self.john_perception

        return {
            "simulation_time": round(
                self.simulation_time,
                2
            ),
            "tick_count": self.tick_count,
            "running": self.running,
            "paused": self.paused,
            "finished": self.finished,
            "result": self.result,
            "player_controlled": self.player_controlled,
            "alive_agents": len(
                self.get_alive_agents()
            ),
            "total_agents": len(self.agents),
            "scenario": self.get_scenario_status(),
            "energy_orbs": (
                self.energy_orbs.get_statistics()
            ),
            "sarah_shield": (
                self.sarah_shield.get_statistics()
            ),
            "health_recovery": (
                self.health_recovery.get_statistics()
            ),
            "john_utility": {
                "action": current.get("action"),
                "score": current.get("score"),
                "destination": current.get(
                    "destination"
                ),
                "route_mode": current.get("mode"),
                "candidate_scores": dict(
                    self.john_scores
                ),
                "enemy_distance": observation.get(
                    "enemy_distance"
                ),
                "plan_changes": len(
                    self.john_strategy_history
                )
            },
            "ai_decisions": (
                self.ai_logger.get_statistics()
            )
        }
