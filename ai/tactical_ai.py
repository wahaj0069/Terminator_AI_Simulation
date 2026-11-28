
import heapq
import itertools
import math

from config import CELL_SIZE


class TacticalAIMixin:

    def tactical_distance(self, first, second):
        return math.dist(
            self.get_agent_grid_position(first),
            self.get_agent_grid_position(second)
        )

    def tactical_position_towards(
        self, start_agent, target_agent, distance
    ):
        sx, sy = self.get_pixel_position(start_agent)
        tx, ty = self.get_pixel_position(target_agent)

        dx = tx - sx
        dy = ty - sy

        length = math.hypot(dx, dy)

        if length < 0.001:
            return self.get_agent_grid_position(start_agent)

        px = sx + dx / length * distance * CELL_SIZE
        py = sy + dy / length * distance * CELL_SIZE

        row = int(py // CELL_SIZE)
        col = int(px // CELL_SIZE)

        if self.environment.is_walkable(row, col):
            return row, col

        return self.pathfinder.find_nearest_walkable(
            (row, col)
        )

    def tactical_threat_distance(self):
        if not self.t1000.alive:
            return math.inf

        return self.tactical_distance(
            self.john, self.t1000
        )

    def tactical_cell_risk(self, position):
        row, col = position

        risk = 0.0

        tile = self.environment.get_tile(row, col)

        if tile == "hazard":
            risk += 100.0

        for dr, dc in [
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1)
        ]:
            nearby_tile = self.environment.get_tile(
                row + dr,
                col + dc
            )

            if nearby_tile == "hazard":
                risk += 8.0

        if self.t1000.alive:
            enemy_row, enemy_col = (
                self.get_agent_grid_position(self.t1000)
            )

            distance = math.hypot(
                row - enemy_row,
                col - enemy_col
            )

            if distance < 1.5:
                risk += 100.0

            elif distance < 3:
                risk += 35.0

            elif distance < 5:
                risk += 12.0

            elif distance < 8:
                risk += 4.0

        return risk

    def tactical_safe_path(self, start, goal):
        start = tuple(start)
        goal = tuple(goal)

        if not self.environment.is_walkable(*start):
            return []

        if not self.environment.is_walkable(*goal):
            return []

        if start == goal:
            return []

        counter = itertools.count()
        frontier = []

        def heuristic(cell):
            return (
                abs(cell[0] - goal[0])
                + abs(cell[1] - goal[1])
            )

        heapq.heappush(
            frontier,
            (
                heuristic(start),
                next(counter),
                start
            )
        )

        cost_so_far = {start: 0.0}
        came_from = {}
        visited = set()

        while frontier:
            _, _, current = heapq.heappop(frontier)

            if current in visited:
                continue

            visited.add(current)

            if current == goal:
                path = [current]

                while current in came_from:
                    current = came_from[current]
                    path.append(current)

                path.reverse()
                return path[1:]

            neighbors = self.environment.get_neighbors(
                current[0],
                current[1]
            )

            for neighbor in neighbors:
                neighbor = tuple(neighbor)

                movement_cost = 1.0
                danger_cost = self.tactical_cell_risk(
                    neighbor
                )

                new_cost = (
                    cost_so_far[current]
                    + movement_cost
                    + danger_cost
                )

                if new_cost < cost_so_far.get(
                    neighbor,
                    math.inf
                ):
                    cost_so_far[neighbor] = new_cost
                    came_from[neighbor] = current

                    priority = (
                        new_cost
                        + heuristic(neighbor)
                    )

                    heapq.heappush(
                        frontier,
                        (
                            priority,
                            next(counter),
                            neighbor
                        )
                    )

        return []

    def choose_destination(self, agent):
        if agent is self.john and not self.player_controlled:
            threat_distance = self.tactical_threat_distance()

            if self.t1000.alive and threat_distance <= 8:
                self.john.set_state("evading")

                destination = (
                    self.get_safe_zone_destination()
                )

                self.log_decision(
                    self.john,
                    "EVADE_THREAT",
                    "T-1000 detected: selecting safer route",
                    destination
                )

                return destination

            if self.john.energy < 30:
                orb = self.nearest_orb_destination(
                    self.john
                )

                if orb is not None:
                    self.john.set_state(
                        "seeking_energy"
                    )

                    self.log_decision(
                        self.john,
                        "SEEK_ENERGY",
                        "Low energy and no immediate threat",
                        orb
                    )

                    return orb

            destination = (
                self.get_safe_zone_destination()
            )

            self.john.set_state("escaping")

            self.log_decision(
                self.john,
                "ESCAPE",
                "Navigating towards safety",
                destination
            )

            return destination

        if agent is self.t800:
            if self.t1000.alive:
                threat_distance = (
                    self.tactical_threat_distance()
                )

                if threat_distance <= 7:
                    destination = (
                        self.get_agent_grid_position(
                            self.t1000
                        )
                    )

                    self.t800.set_state("intercepting")

                    self.log_decision(
                        self.t800,
                        "INTERCEPT",
                        "Engaging approaching T-1000",
                        destination
                    )

                    return destination

                destination = (
                    self.tactical_position_towards(
                        self.john,
                        self.t1000,
                        2.0
                    )
                )

                if destination is not None:
                    if (
                        self.tactical_distance(
                            self.t800,
                            self.john
                        ) <= 3
                        and self.get_agent_grid_position(
                            self.t800
                        ) == destination
                    ):
                        return None

                    self.t800.set_state("positioning")

                    self.log_decision(
                        self.t800,
                        "PROTECTIVE_POSITION",
                        "Moving between John and T-1000",
                        destination
                    )

                    return destination

        if agent is self.sarah:
            if self.t1000.alive:
                threat_distance = (
                    self.tactical_threat_distance()
                )

                if threat_distance <= 5:
                    destination = (
                        self.get_sarah_defense_destination()
                    )

                    self.sarah.set_state("defending")

                    self.log_decision(
                        self.sarah,
                        "DEFEND",
                        "Supporting John against nearby threat",
                        destination
                    )

                    return destination

                destination = (
                    self.tactical_position_towards(
                        self.john,
                        self.t1000,
                        1.0
                    )
                )

                if destination is not None:
                    self.sarah.set_state("supporting")

                    self.log_decision(
                        self.sarah,
                        "SUPPORT_POSITION",
                        "Moving towards defensive position",
                        destination
                    )

                    return destination

        return super().choose_destination(agent)

    def calculate_path(self, agent, destination):
        if agent is not self.john or self.player_controlled:
            return super().calculate_path(
                agent,
                destination
            )

        if destination is None:
            return super().calculate_path(
                agent,
                destination
            )

        start = self.get_agent_grid_position(agent)
        goal = tuple(destination)

        if not self.environment.is_walkable(*goal):
            goal = (
                self.pathfinder.find_nearest_walkable(
                    goal
                )
            )

        if goal is None:
            return super().calculate_path(
                agent,
                destination
            )

        path = self.tactical_safe_path(
            start,
            goal
        )

        self.paths[agent] = list(path)
        self.destinations[agent] = destination

        if not path and start != goal:
            self.log_event(
                agent,
                "PATH_FAILED",
                "No safe route found to destination",
                destination
            )
