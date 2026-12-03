import math
import random
from collections import deque

from simulation.engine import SimulationEngine


class PursuitIntelligence:

    def __init__(self, engine):
        self.engine = engine
        self.reset()

    def reset(self, seed=None):
        self.rng = random.Random(
            4199 if seed is None else int(seed) + 4199
        )

        self.last_seen = None
        self.previous_seen = None
        self.last_seen_time = None
        self.last_observation_time = None
        self.velocity = (0.0, 0.0)

        self.target_visible = False
        self.action = None
        self.destination = None
        self.scores = {}

        self.next_review = 0.0
        self.last_distance = None
        self.stalled_reviews = 0

        self.failed_goals = {}
        self.search_index = 0
        self.search_points = []
        self.history = []
        self.recent_positions = deque(maxlen=12)

        self.prepare_search_points()

    def prepare_search_points(self):
        environment = self.engine.environment

        points = [
            (11, 8),
            (11, 20),
            (11, 31),
            (11, 43),
            (23, 42),
            (23, 30),
            (23, 16),
            (23, 4),
            (14, 16),
            (14, 30),
            (9, 30),
            (9, 16)
        ]

        self.search_points = [
            point
            for point in points
            if environment.is_walkable(*point)
            and environment.get_tile(*point) != "hazard"
        ]

        if not self.search_points:
            self.search_points = [
                self.engine.get_agent_grid_position(
                    self.engine.t1000
                )
            ]

        self.rng.shuffle(self.search_points)

    def line_of_sight(self, start, finish):
        environment = self.engine.environment

        row0, col0 = start
        row1, col1 = finish

        dr = abs(row1 - row0)
        dc = abs(col1 - col0)

        step_r = 1 if row0 < row1 else -1
        step_c = 1 if col0 < col1 else -1

        error = dc - dr
        row, col = row0, col0

        while (row, col) != (row1, col1):
            doubled = 2 * error

            if doubled > -dr:
                error -= dr
                col += step_c

            if doubled < dc:
                error += dc
                row += step_r

            if (row, col) == (row1, col1):
                break

            if environment.get_tile(
                row, col
            ) in ("building", "obstacle"):
                return False

        return True

    def observe(self):
        engine = self.engine
        enemy = engine.t1000
        john = engine.john
        now = engine.simulation_time

        enemy_pos = engine.get_agent_grid_position(
            enemy
        )

        john_pos = engine.get_agent_grid_position(
            john
        )

        distance = math.dist(
            enemy_pos,
            john_pos
        )

        visible = (
            john.alive
            and distance <= enemy.vision
            and self.line_of_sight(
                enemy_pos, john_pos
            )
        )

        was_visible = self.target_visible
        self.target_visible = visible
        enemy.target_visible = visible

        if visible:
            if (
                self.last_seen is not None
                and self.last_observation_time is not None
            ):
                elapsed = (
                    now - self.last_observation_time
                )

                if elapsed >= 0.2:
                    self.velocity = (
                        max(
                            -2.0,
                            min(
                                2.0,
                                (
                                    john_pos[0]
                                    - self.last_seen[0]
                                ) / elapsed
                            )
                        ),
                        max(
                            -2.0,
                            min(
                                2.0,
                                (
                                    john_pos[1]
                                    - self.last_seen[1]
                                ) / elapsed
                            )
                        )
                    )

                    self.previous_seen = self.last_seen

            if not was_visible:
                enemy.targets_detected += 1

            self.last_seen = john_pos
            self.last_seen_time = now
            self.last_observation_time = now

            enemy.last_known_position = john_pos

        self.recent_positions.append(
            enemy_pos
        )

        return {
            "time": now,
            "position": enemy_pos,
            "visible": visible,
            "distance": distance if visible else None,
            "last_seen": self.last_seen,
            "age": (
                math.inf
                if self.last_seen_time is None
                else now - self.last_seen_time
            ),
            "velocity": self.velocity,
            "shield": engine.sarah_shield.active
        }

    def valid_goal(self, candidate):
        if candidate is None:
            return None

        environment = self.engine.environment

        row = int(round(candidate[0]))
        col = int(round(candidate[1]))

        if (
            environment.is_walkable(row, col)
            and environment.get_tile(
                row, col
            ) != "hazard"
        ):
            return row, col

        for radius in range(1, 4):
            options = []

            for dr in range(
                -radius, radius + 1
            ):
                for dc in range(
                    -radius, radius + 1
                ):
                    if max(
                        abs(dr), abs(dc)
                    ) != radius:
                        continue

                    point = (
                        row + dr,
                        col + dc
                    )

                    if (
                        environment.is_walkable(*point)
                        and environment.get_tile(*point)
                        != "hazard"
                    ):
                        options.append(point)

            if options:
                return min(
                    options,
                    key=lambda point: math.dist(
                        point,
                        (row, col)
                    )
                )

        return None

    def route(self, target):
        if target is None:
            return None

        engine = self.engine

        start = engine.get_agent_grid_position(
            engine.t1000
        )

        if start == target:
            return []

        path = engine.pathfinder.find_path(
            start,
            target
        )

        return list(path) if path else None

    def predict_position(
        self,
        position,
        seconds
    ):
        vr, vc = self.velocity

        return self.valid_goal(
            (
                position[0] + vr * seconds,
                position[1] + vc * seconds
            )
        )

    def flank_positions(
        self,
        john_pos,
        enemy_pos
    ):
        vr, vc = self.velocity

        if math.hypot(vr, vc) < 0.1:
            vr = (
                john_pos[0] - enemy_pos[0]
            )
            vc = (
                john_pos[1] - enemy_pos[1]
            )

        length = max(
            0.01,
            math.hypot(vr, vc)
        )

        forward_r = vr / length
        forward_c = vc / length

        side_r = -forward_c
        side_c = forward_r

        results = []

        for direction in (-1, 1):
            candidate = (
                john_pos[0]
                + forward_r * 3
                + side_r * direction * 4,

                john_pos[1]
                + forward_c * 3
                + side_c * direction * 4
            )

            goal = self.valid_goal(
                candidate
            )

            if goal is not None:
                results.append(goal)

        return results

    def search_goal(self, observation):
        here = observation["position"]

        if (
            self.last_seen is not None
            and observation["age"] < 10
        ):
            if math.dist(
                here, self.last_seen
            ) > 1.5:
                return (
                    "INVESTIGATE",
                    self.valid_goal(
                        self.last_seen
                    )
                )

            predicted = self.predict_position(
                self.last_seen,
                min(
                    3.0,
                    observation["age"]
                )
            )

            if (
                predicted is not None
                and math.dist(
                    here, predicted
                ) > 1.0
            ):
                return (
                    "SEARCH_TRAIL",
                    predicted
                )

        for _ in range(
            len(self.search_points)
        ):
            goal = self.search_points[
                self.search_index
                % len(self.search_points)
            ]

            if math.dist(
                here, goal
            ) <= 1.4:
                self.search_index += 1
                continue

            if self.route(goal) is not None:
                return "SEARCH", goal

            self.search_index += 1

        return "SEARCH", here

    def decide(self):
        engine = self.engine
        enemy = engine.t1000
        now = engine.simulation_time

        if (
            not enemy.alive
            or not engine.john.alive
        ):
            return None

        if (
            self.action is not None
            and now < self.next_review
        ):
            return self.destination

        observation = self.observe()
        here = observation["position"]

        if (
            self.destination is not None
            and self.action != "SEARCH"
        ):
            distance = math.dist(
                here,
                self.destination
            )

            if (
                self.last_distance is not None
                and distance
                >= self.last_distance - 0.3
            ):
                self.stalled_reviews += 1
            else:
                self.stalled_reviews = 0

            if self.stalled_reviews >= 4:
                self.failed_goals[
                    self.destination
                ] = now + 6.0

                engine.log_event(
                    enemy,
                    "TACTIC_FAILED",
                    (
                        f"{self.action} failed "
                        "to make progress"
                    ),
                    self.destination
                )

                self.action = None
                self.stalled_reviews = 0

        for goal, expiry in list(
            self.failed_goals.items()
        ):
            if now >= expiry:
                del self.failed_goals[goal]

        candidates = []

        def offer(
            action,
            goal,
            base_score,
            explanation
        ):
            goal = self.valid_goal(goal)

            if (
                goal is None
                or goal in self.failed_goals
            ):
                return

            path = self.route(goal)

            if path is None:
                return

            shield_penalty = 0.0

            if observation["shield"]:
                shield_penalty = sum(
                    8
                    for cell in path
                    if engine.sarah_shield.contains_point(
                        *engine.grid_center(*cell)
                    )
                )

            score = (
                base_score
                - 0.85 * len(path)
                - shield_penalty
            )

            if self.action == action:
                score += 5.5

            candidates.append(
                (
                    score,
                    action,
                    goal,
                    explanation,
                    len(path)
                )
            )

        if observation["visible"]:
            john_pos = observation["last_seen"]
            velocity = observation["velocity"]
            gap = observation["distance"]

            offer(
                "PURSUE",
                john_pos,
                60 + (
                    15 if gap <= 3 else 0
                ),
                "John visible: direct pursuit"
            )

            moving = (
                math.hypot(*velocity) >= 0.2
            )

            if moving:
                lead = max(
                    1.0,
                    min(
                        5.0,
                        gap / max(
                            1.0,
                            enemy.speed * 2.2
                        )
                    )
                )

                projected = self.predict_position(
                    john_pos,
                    lead
                )

                offer(
                    "INTERCEPT",
                    projected,
                    75,
                    (
                        "Predicting John's "
                        "future position"
                    )
                )

                for goal in self.flank_positions(
                    john_pos,
                    here
                ):
                    offer(
                        "FLANK",
                        goal,
                        66,
                        (
                            "Approaching John "
                            "from the side"
                        )
                    )

            safe_zone = (
                engine.get_safe_zone_destination()
            )

            if math.dist(
                john_pos,
                safe_zone
            ) < 14:
                direction = (
                    safe_zone[0] - john_pos[0],
                    safe_zone[1] - john_pos[1]
                )

                length = max(
                    1.0,
                    math.hypot(*direction)
                )

                block = (
                    john_pos[0]
                    + 5 * direction[0] / length,

                    john_pos[1]
                    + 5 * direction[1] / length
                )

                offer(
                    "BLOCK_ESCAPE",
                    block,
                    79,
                    (
                        "Cutting off the route "
                        "towards the safe zone"
                    )
                )

        else:
            action, goal = self.search_goal(
                observation
            )

            if self.last_seen is None:
                reason = (
                    "No confirmed sighting; "
                    "searching street network"
                )
            else:
                reason = (
                    "John no longer visible; "
                    "investigating previous location"
                )

            offer(
                action,
                goal,
                65,
                reason
            )

        if candidates:
            candidates.sort(
                key=lambda item: item[0],
                reverse=True
            )

            selected = candidates[0]

        else:
            action, goal = self.search_goal(
                observation
            )

            selected = (
                0.0,
                action,
                goal,
                "Fallback search",
                0
            )

        (
            score,
            action,
            destination,
            reason,
            steps
        ) = selected

        changed = (
            action != self.action
            or destination != self.destination
        )

        self.scores = {
            name: round(value, 2)
            for (
                value,
                name,
                _,
                _,
                _
            ) in candidates
        }

        self.action = action
        self.destination = destination

        self.next_review = now + 0.85

        self.last_distance = (
            math.dist(here, destination)
            if destination is not None
            else None
        )

        enemy.set_state(
            action.lower()
        )

        if changed:
            engine.path_timers[enemy] = (
                engine.path_interval
            )

            engine.paths[enemy] = []

            engine.log_decision(
                enemy,
                action,
                (
                    f"{reason}; "
                    f"score={score:.1f}; "
                    f"path={steps}; "
                    f"visible={observation['visible']}; "
                    f"last_known={self.last_seen}"
                ),
                destination
            )

            self.history.append(
                {
                    "time": round(now, 2),
                    "decision": action,
                    "destination": destination,
                    "score": round(score, 2),
                    "visible": observation["visible"]
                }
            )

        return destination

    def statistics(self):
        return {
            "action": self.action,
            "destination": self.destination,
            "target_visible": self.target_visible,
            "last_seen": self.last_seen,
            "last_seen_time": self.last_seen_time,
            "candidate_scores": dict(self.scores),
            "strategy_changes": len(self.history),
            "failed_goals": len(self.failed_goals)
        }


class AdvancedSimulationEngine(SimulationEngine):

    def __init__(self, environment):
        super().__init__(environment)

        self.pursuit_ai = PursuitIntelligence(
            self
        )

    def reset(self):
        super().reset()
        self.pursuit_ai.reset()

    def apply_scenario(self, scenario):
        result = super().apply_scenario(
            scenario
        )

        self.pursuit_ai.reset(
            scenario["seed"]
        )

        return result

    def choose_destination(self, agent):
        if (
            agent is self.t1000
            and not self.player_controlled
        ):
            return self.pursuit_ai.decide()

        return super().choose_destination(
            agent
        )

    def get_statistics(self):
        result = super().get_statistics()

        result["t1000_intelligence"] = (
            self.pursuit_ai.statistics()
        )

        return result
