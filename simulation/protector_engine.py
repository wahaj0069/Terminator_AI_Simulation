
import math
from collections import deque

from simulation.advanced_engine import AdvancedSimulationEngine


class GuardianIntelligence:
    def __init__(self, engine):
        self.engine = engine
        self.reset()

    def reset(self):
        self.action = None
        self.destination = None
        self.score = None
        self.scores = {}
        self.next_review = 0.0
        self.last_seen_enemy = None
        self.last_seen_time = None
        self.enemy_visible = False
        self.decisions = []
        self.recent_john_positions = deque(maxlen=5)
        self.protection_events = 0
        self.damage_interceptions = 0

    def cell(self, agent):
        return self.engine.get_agent_grid_position(agent)

    def gap(self, a, b):
        return math.dist(a, b)

    def visible(self, observer, other):
        if not observer.alive or not other.alive:
            return False

        start = self.cell(observer)
        end = self.cell(other)

        if self.gap(start, end) > observer.vision:
            return False

        row, col = start
        end_row, end_col = end

        delta_row = abs(end_row - row)
        delta_col = abs(end_col - col)

        step_row = 1 if row < end_row else -1
        step_col = 1 if col < end_col else -1

        error = delta_col - delta_row
        environment = self.engine.environment

        while (row, col) != end:
            double_error = error * 2

            if double_error > -delta_row:
                error -= delta_row
                col += step_col

            if double_error < delta_col:
                error += delta_col
                row += step_row

            if (
                (row, col) != end
                and environment.get_tile(
                    row, col
                ) in (
                    "building",
                    "obstacle",
                    "water"
                )
            ):
                return False

        return True

    def nearest_walkable(
        self,
        value,
        from_position=None
    ):
        if value is None:
            return None

        environment = self.engine.environment

        point = (
            int(round(value[0])),
            int(round(value[1]))
        )

        if (
            environment.is_walkable(*point)
            and environment.get_tile(*point)
            != "hazard"
        ):
            return point

        for radius in range(1, 5):
            options = []

            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    if max(abs(dr), abs(dc)) != radius:
                        continue

                    candidate = (
                        point[0] + dr,
                        point[1] + dc
                    )

                    if (
                        environment.is_walkable(*candidate)
                        and environment.get_tile(
                            *candidate
                        ) != "hazard"
                    ):
                        options.append(candidate)

            if options:
                reference = (
                    from_position
                    if from_position is not None
                    else point
                )

                options.sort(
                    key=lambda p: (
                        self.gap(p, point),
                        self.gap(p, reference)
                    )
                )

                return options[0]

        return None

    def point_between(
        self,
        first,
        second,
        distance
    ):
        dr = second[0] - first[0]
        dc = second[1] - first[1]

        length = max(
            0.001,
            math.hypot(dr, dc)
        )

        step = min(distance, length)

        return self.nearest_walkable(
            (
                first[0] + dr / length * step,
                first[1] + dc / length * step
            ),
            first
        )

    def route(self, start, target):
        if target is None:
            return None

        if start == target:
            return []

        result = self.engine.pathfinder.find_path(
            start,
            target
        )

        return list(result) if result else None

    def observe(self):
        engine = self.engine
        now = engine.simulation_time

        john = engine.john
        guardian = engine.t800
        enemy = engine.t1000

        john_pos = self.cell(john)
        guardian_pos = self.cell(guardian)

        self.recent_john_positions.append(
            john_pos
        )

        if not enemy.alive:
            self.last_seen_enemy = None
            self.last_seen_time = None

        self.enemy_visible = self.visible(
            guardian,
            enemy
        )

        if self.enemy_visible:
            self.last_seen_enemy = self.cell(enemy)
            self.last_seen_time = now

        elif (
            self.last_seen_time is not None
            and now - self.last_seen_time > 8
        ):
            self.last_seen_enemy = None

        known_enemy = self.last_seen_enemy

        john_enemy_gap = (
            self.gap(john_pos, known_enemy)
            if known_enemy is not None
            else math.inf
        )

        john_guardian_gap = self.gap(
            john_pos,
            guardian_pos
        )

        john_hp = (
            john.health
            / max(1, john.max_health)
        )

        guardian_hp = (
            guardian.health
            / max(1, guardian.max_health)
        )

        if len(self.recent_john_positions) >= 2:
            older = self.recent_john_positions[0]

            travel = (
                john_pos[0] - older[0],
                john_pos[1] - older[1]
            )
        else:
            travel = (0, 0)

        if engine.player_controlled:
            desired = (
                engine.get_safe_zone_destination()
            )

        else:
            john_plan = (
                getattr(engine, "john_plan", None)
                or {}
            )

            desired = (
                john_plan.get("destination")
                or engine.get_safe_zone_destination()
            )

        return {
            "now": now,
            "john": john_pos,
            "guardian": guardian_pos,
            "enemy": known_enemy,
            "enemy_visible": self.enemy_visible,
            "enemy_gap": john_enemy_gap,
            "guardian_gap": john_guardian_gap,
            "john_hp": john_hp,
            "guardian_hp": guardian_hp,
            "john_moving": bool(
                travel[0] or travel[1]
            ),
            "desired": (
                tuple(desired)
                if desired is not None
                else john_pos
            ),
            "shield_active": (
                engine.sarah_shield.active
            )
        }

    def decide(self):
        engine = self.engine
        guardian = engine.t800
        john = engine.john

        if (
            not guardian.alive
            or not john.alive
        ):
            return None

        now = engine.simulation_time

        if (
            self.action is not None
            and now < self.next_review
        ):
            return self.destination

        o = self.observe()

        j = o["john"]
        g = o["guardian"]
        e = o["enemy"]

        gap = o["enemy_gap"]
        guardian_gap = o["guardian_gap"]

        hp_need = 1.0 - o["john_hp"]
        health_ratio = o["guardian_hp"]

        threat = (
            max(
                0.0,
                min(1.0, (11 - gap) / 11)
            )
            if e is not None
            else 0.0
        )

        candidates = []

        def offer(
            action,
            target,
            base,
            reason
        ):
            target = (
                self.nearest_walkable(target, g)
                if target is not None
                else None
            )

            if (
                target is None
                and action != "HOLD_GUARD"
            ):
                return

            path = (
                self.route(g, target)
                if target is not None
                else []
            )

            if path is None:
                return

            hazards = sum(
                engine.environment.get_tile(
                    *cell
                ) == "hazard"
                for cell in path
            )

            travel_cost = (
                len(path) * 0.9
                + hazards * 18
            )

            separation = (
                self.gap(j, target)
                if target is not None
                else guardian_gap
            )

            separation_cost = (
                max(0, separation - 5)
                * (3.5 + threat * 5)
            )

            score = (
                base
                - travel_cost
                - separation_cost
            )

            if action == self.action:
                score += 6.5

            candidates.append(
                {
                    "action": action,
                    "target": target,
                    "score": round(score, 2),
                    "reason": reason,
                    "route_length": len(path)
                }
            )

        if guardian_gap <= 2.6:
            offer(
                "HOLD_GUARD",
                None,
                77 if e is None else 43,
                "Holding protective distance from John"
            )

        if guardian_gap > 2.4:
            follow = self.point_between(
                j,
                g,
                1.3
            )

            offer(
                "ESCORT",
                follow or j,
                (
                    80
                    + min(35, guardian_gap * 3)
                    + hp_need * 10
                ),
                "Rejoining John and restoring close protection"
            )

        desired = o["desired"]

        if (
            self.gap(j, desired) > 2
            and guardian_gap < 6
        ):
            lead = self.point_between(
                j,
                desired,
                2.2
            )

            offer(
                "LEAD_ESCORT",
                lead,
                (
                    74
                    + (
                        7 if o["john_moving"]
                        else 0
                    )
                ),
                "Moving ahead along John's selected route"
            )

        if e is not None:
            between = self.point_between(
                j,
                e,
                2.0
            )

            urgency = (
                48 * threat
                + 22 * hp_need
            )

            if o["shield_active"]:
                urgency -= 8

            offer(
                "INTERPOSE",
                between,
                68 + urgency,
                "Taking position between T-1000 and John"
            )

            if (
                gap <= 6.5
                and guardian_gap <= 9
            ):
                offer(
                    "INTERCEPT",
                    e,
                    (
                        69
                        + 57 * threat
                        + 19 * hp_need
                        + 9 * health_ratio
                    ),
                    "Closing with T-1000 to prevent an attack on John"
                )

            if (
                gap <= 3.5
                and o["enemy_visible"]
            ):
                emergency = self.point_between(
                    j,
                    e,
                    min(1.5, gap)
                )

                offer(
                    "EMERGENCY_COVER",
                    emergency,
                    132 + 28 * hp_need,
                    "Immediate threat to John: prioritising bodyguard position"
                )

            if (
                health_ratio < 0.28
                and gap > 3.5
            ):
                fallback = self.point_between(
                    j,
                    g,
                    1.4
                )

                offer(
                    "DEFENSIVE_FALLBACK",
                    fallback or j,
                    92 + 20 * (
                        1 - health_ratio
                    ),
                    "Protector badly damaged: maintaining a closer defensive formation"
                )

        if not candidates:
            offer(
                "ESCORT",
                j,
                65,
                "Fallback to John's current location"
            )

        if not candidates:
            return None

        candidates.sort(
            key=lambda c: c["score"],
            reverse=True
        )

        winner = candidates[0]

        previous = next(
            (
                candidate
                for candidate in candidates
                if (
                    candidate["action"]
                    == self.action
                    and candidate["target"]
                    == self.destination
                )
            ),
            None
        )

        emergency = (
            gap <= 3.5
            and o["enemy_visible"]
        )

        if (
            previous is not None
            and not emergency
            and winner["score"]
            < previous["score"] + 7
        ):
            winner = previous

        action = winner["action"]
        target = winner["target"]

        changed = (
            action != self.action
            or target != self.destination
        )

        self.action = action
        self.destination = target
        self.score = winner["score"]

        self.scores = {}

        for candidate in candidates:
            key = candidate["action"]

            self.scores[key] = max(
                self.scores.get(
                    key,
                    -math.inf
                ),
                candidate["score"]
            )

        self.next_review = now + 0.75

        states = {
            "HOLD_GUARD": "guarding",
            "ESCORT": "following",
            "LEAD_ESCORT": "escorting",
            "INTERPOSE": "protecting",
            "INTERCEPT": "intercepting",
            "EMERGENCY_COVER": "defending",
            "DEFENSIVE_FALLBACK": "regrouping"
        }

        guardian.set_state(
            states.get(action, "guarding")
        )

        if changed:
            engine.path_timers[guardian] = (
                engine.path_interval
            )

            engine.paths[guardian] = []

            if action == "EMERGENCY_COVER":
                self.protection_events += 1

            engine.log_decision(
                guardian,
                action,
                (
                    f"{winner['reason']}; "
                    f"utility={winner['score']:.1f}; "
                    f"John HP={john.health:.0f}; "
                    f"T-800 HP={guardian.health:.0f}; "
                    f"enemy_visible={o['enemy_visible']}; "
                    f"enemy_gap="
                    f"{'unknown' if math.isinf(gap) else f'{gap:.1f}'}; "
                    f"route={winner['route_length']}"
                ),
                target
            )

            self.decisions.append(
                {
                    "time": round(now, 2),
                    "action": action,
                    "target": target,
                    "score": winner["score"],
                    "enemy_visible": (
                        o["enemy_visible"]
                    )
                }
            )

        return target

    def statistics(self):
        return {
            "action": self.action,
            "destination": self.destination,
            "score": self.score,
            "enemy_visible": self.enemy_visible,
            "last_seen_enemy": self.last_seen_enemy,
            "candidate_scores": dict(
                self.scores
            ),
            "strategy_changes": len(
                self.decisions
            ),
            "emergency_responses": (
                self.protection_events
            ),
            "intercepted_attacks": (
                self.damage_interceptions
            )
        }


class ProtectorSimulationEngine(
    AdvancedSimulationEngine
):

    def __init__(self, environment):
        super().__init__(environment)

        self.guardian_ai = GuardianIntelligence(
            self
        )

    def reset(self):
        super().reset()

        self.guardian_ai.reset()

    def apply_scenario(self, scenario):
        result = super().apply_scenario(
            scenario
        )

        self.guardian_ai.reset()

        return result

    def choose_destination(self, agent):
        if (
            agent is self.t800
            and not self.player_controlled
        ):
            return self.guardian_ai.decide()

        return super().choose_destination(
            agent
        )

    def attempt_attack(
        self,
        attacker,
        target,
        damage,
        attack_range
    ):
        if (
            not self.player_controlled
            and attacker is self.t1000
            and target is self.john
            and self.t800.alive
            and self.john.alive
        ):
            protected_by_sarah = (
                self.sarah_shield.active
                and self.sarah_shield.contains_point(
                    *self.get_pixel_position(
                        self.john
                    )
                )
            )

            if not protected_by_sarah:
                guard_gap = self.distance(
                    self.t800,
                    self.john
                )

                enemy_guard_gap = self.distance(
                    self.t1000,
                    self.t800
                )

                enemy_john_gap = self.distance(
                    self.t1000,
                    self.john
                )

                if (
                    guard_gap <= 2.0
                    and enemy_guard_gap <= attack_range
                    and enemy_guard_gap
                    <= enemy_john_gap + 0.3
                ):
                    redirected = (
                        super().attempt_attack(
                            attacker,
                            self.t800,
                            damage,
                            attack_range
                        )
                    )

                    if redirected:
                        self.guardian_ai.damage_interceptions += 1

                        self.log_event(
                            self.t800,
                            "BODYGUARD_INTERCEPT",
                            "Intercepted T-1000 attack intended for John",
                            self.john.name
                        )

                    return redirected

        return super().attempt_attack(
            attacker,
            target,
            damage,
            attack_range
        )

    def get_statistics(self):
        stats = super().get_statistics()

        stats["t800_intelligence"] = (
            self.guardian_ai.statistics()
        )

        return stats
