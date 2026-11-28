
import math
import random

from ai.pathfinding import AStarPathfinder


class DecisionSystem:
    def __init__(self, environment):
        self.environment = environment
        self.pathfinder = AStarPathfinder(environment)
        self.random = random.Random(42)

        self.decisions_made = 0
        self.movements_made = 0
        self.failed_movements = 0

        self.agent_destinations = {}
        self.wander_destinations = {}

    def distance(self, first, second):
        return math.dist(
            first.get_position(),
            second.get_position()
        )

    def is_near(self, first, second, distance=1):
        return self.distance(first, second) <= distance

    def move_to(self, agent, destination):
        if not agent.alive:
            return False

        if destination is None:
            return False

        destination = tuple(destination)

        if agent.get_position() == destination:
            agent.set_path([])
            return True

        if not self.environment.is_walkable(
            destination[0], destination[1]
        ):
            destination = (
                self.pathfinder.find_nearest_walkable(
                    destination
                )
            )

            if destination is None:
                return False

        previous_destination = (
            self.agent_destinations.get(agent)
        )

        needs_new_path = (
            previous_destination != destination
            or not agent.path
        )

        if needs_new_path:
            path = self.pathfinder.find_path(
                agent.get_position(),
                destination
            )

            if not path:
                self.failed_movements += 1
                return False

            agent.set_path(path)
            self.agent_destinations[agent] = destination

        if not agent.path:
            return False

        next_position = agent.path[0]

        current_row, current_col = (
            agent.get_position()
        )

        next_row, next_col = next_position

        if abs(next_row - current_row) + abs(
            next_col - current_col
        ) != 1:
            agent.set_path([])
            self.agent_destinations.pop(agent, None)
            self.failed_movements += 1
            return False

        if not self.environment.is_walkable(
            next_row, next_col
        ):
            agent.set_path([])
            self.agent_destinations.pop(agent, None)
            self.failed_movements += 1
            return False

        moved = agent.follow_path(
            self.environment
        )

        if moved:
            self.movements_made += 1
            return True

        self.failed_movements += 1
        return False

    def move_near(self, agent, target, distance=1):
        if not agent.alive or not target.alive:
            return False

        if self.is_near(agent, target, distance):
            return True

        target_position = target.get_position()

        destination = (
            self.pathfinder.find_nearest_walkable(
                target_position
            )
        )

        if destination is None:
            return False

        return self.move_to(agent, destination)

    def choose_escape_destination(self, agent, threat):
        candidates = []

        current_distance = self.distance(
            agent, threat
        )

        for row, col in self.environment.get_neighbors(
            agent.row, agent.col
        ):
            distance = math.dist(
                (row, col),
                threat.get_position()
            )

            if distance > current_distance:
                candidates.append(
                    (distance, (row, col))
                )

        if not candidates:
            return None

        candidates.sort(reverse=True)
        return candidates[0][1]

    def decide_john(self, john, agents):
        if not john.alive:
            return

        if john.check_safe_zone(self.environment):
            john.set_state("safe")
            return

        threats = john.detect_threats(agents)

        safe_zone = self.environment.get_location(
            "Safe Zone"
        )

        if safe_zone:
            destination = safe_zone.get("position")

            if threats:
                john.set_state("escaping")
            else:
                john.set_state("moving_to_safety")

            self.move_to(john, destination)
            john.check_safe_zone(self.environment)
            return

        if threats:
            destination = (
                self.choose_escape_destination(
                    john, threats[0]
                )
            )

            if destination:
                john.set_state("fleeing")
                self.move_to(john, destination)
                return

        john.set_state("exploring")
        self.wander(john)

    def decide_t800(self, t800, agents):
        if not t800.alive:
            return

        enemies = [
            agent for agent in agents
            if agent.agent_type == "t1000"
            and agent.alive
        ]

        if enemies:
            enemy = min(
                enemies,
                key=lambda agent: self.distance(
                    t800, agent
                )
            )

            john = t800.protectee

            if john and john.alive:
                threat_to_john = self.distance(
                    john, enemy
                )

                if (
                    threat_to_john <= 8
                    or self.distance(t800, enemy) <= 6
                ):
                    t800.set_state("intercepting")

                    if self.is_near(t800, enemy, 2):
                        t800.set_state("attacking")
                    else:
                        self.move_near(t800, enemy, 2)

                    return

        john = t800.protectee

        if john and john.alive:
            if self.distance(t800, john) > 2:
                t800.set_state("guarding")
                self.move_near(t800, john, 2)
            else:
                t800.set_state("protecting")

    def decide_t1000(self, t1000, agents):
        if not t1000.alive:
            return

        targets = [
            agent for agent in agents
            if agent.agent_type in ("john", "sarah")
            and agent.alive
        ]

        if not targets:
            t1000.set_state("searching")
            self.wander(t1000)
            return

        john = next(
            (
                agent for agent in targets
                if agent.agent_type == "john"
            ),
            None
        )

        target = john if john else min(
            targets,
            key=lambda agent: self.distance(
                t1000, agent
            )
        )

        t1000.current_target = target

        if self.is_near(t1000, target, 1.5):
            t1000.set_state("attacking")
            return

        t1000.set_state("hunting")

        t1000.last_known_position = (
            target.get_position()
        )

        self.move_near(t1000, target, 1)

    def decide_sarah(self, sarah, agents):
        if not sarah.alive:
            return

        john = sarah.john

        threats = [
            agent for agent in agents
            if agent.agent_type == "t1000"
            and agent.alive
        ]

        if threats:
            threat = min(
                threats,
                key=lambda agent: self.distance(
                    sarah, agent
                )
            )

            if john and john.alive:
                if self.distance(john, threat) <= 5:
                    if self.is_near(sarah, threat, 2):
                        sarah.set_state("defending")
                    else:
                        sarah.set_state("intercepting")
                        self.move_near(sarah, threat, 2)

                    return

        if john and john.alive:
            if self.distance(sarah, john) > 2:
                sarah.set_state("following_john")
                self.move_near(sarah, john, 2)
            else:
                sarah.set_state("protecting")

    def decide_police(self, officer, agents):
        if not officer.alive:
            return

        suspects = [
            agent for agent in agents
            if agent.agent_type == "t1000"
            and agent.alive
            and self.distance(officer, agent)
            <= officer.vision
        ]

        if suspects:
            suspect = min(
                suspects,
                key=lambda agent: self.distance(
                    officer, agent
                )
            )

            officer.current_suspect = suspect

            if self.is_near(officer, suspect, 2):
                officer.set_state("attacking")
            else:
                officer.set_state("pursuing")
                self.move_near(
                    officer, suspect, 2
                )

            return

        officer.current_suspect = None

        if officer.patrol_points:
            destination = officer.patrol_points[
                officer.patrol_index
            ]

            if officer.get_position() == destination:
                officer.patrol_index = (
                    officer.patrol_index + 1
                ) % len(officer.patrol_points)

                destination = officer.patrol_points[
                    officer.patrol_index
                ]

            officer.set_state("patrolling")
            self.move_to(officer, destination)

        else:
            officer.set_state("wandering")
            self.wander(officer)

    def wander(self, agent):
        if not agent.alive:
            return False

        destination = self.wander_destinations.get(
            agent
        )

        if (
            destination is None
            or agent.get_position() == destination
        ):
            neighbors = [
                position
                for position in self.environment.get_neighbors(
                    agent.row, agent.col
                )
                if self.environment.is_walkable(
                    position[0], position[1]
                )
            ]

            if not neighbors:
                return False

            destination = self.random.choice(
                neighbors
            )

            self.wander_destinations[agent] = (
                destination
            )

        return self.move_to(agent, destination)

    def update_agent(self, agent, agents):
        if not agent.alive:
            return

        self.decisions_made += 1

        if agent.agent_type == "john":
            self.decide_john(agent, agents)

        elif agent.agent_type == "t800":
            self.decide_t800(agent, agents)

        elif agent.agent_type == "t1000":
            self.decide_t1000(agent, agents)

        elif agent.agent_type == "sarah":
            self.decide_sarah(agent, agents)

        elif agent.agent_type == "police":
            self.decide_police(agent, agents)

    def update_all(self, agents):
        results = {}

        for agent in agents:
            self.update_agent(agent, agents)
            results[agent.name] = agent.state

        return results

    def get_statistics(self):
        return {
            "decisions_made": self.decisions_made,
            "movements_made": self.movements_made,
            "failed_movements": self.failed_movements,
            "pathfinding": (
                self.pathfinder.get_statistics()
            )
        }

    def reset_statistics(self):
        self.decisions_made = 0
        self.movements_made = 0
        self.failed_movements = 0

        self.agent_destinations.clear()
        self.wander_destinations.clear()

        self.pathfinder.reset_statistics()
