
from config import GRID_ROWS, GRID_COLS


class Grid:
    def __init__(self):
        self.rows = GRID_ROWS
        self.cols = GRID_COLS

        # Every cell starts as open ground
        self.cells = [
            ["ground" for _ in range(self.cols)]
            for _ in range(self.rows)
        ]

        self.walkable_types = {
            "ground",
            "road",
            "sidewalk",
            "park",
            "safe_zone",
            "hazard"
        }

    def in_bounds(self, row, col):
        return (
            0 <= row < self.rows
            and 0 <= col < self.cols
        )

    def get_cell(self, row, col):
        if self.in_bounds(row, col):
            return self.cells[row][col]
        return None

    def set_cell(self, row, col, cell_type):
        if not self.in_bounds(row, col):
            return False

        self.cells[row][col] = cell_type
        return True

    def is_walkable(self, row, col):
        if not self.in_bounds(row, col):
            return False

        return (
            self.cells[row][col]
            in self.walkable_types
        )

    def get_neighbors(self, row, col):
        neighbors = []

        directions = [
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1)
        ]

        for dr, dc in directions:
            new_row = row + dr
            new_col = col + dc

            if self.is_walkable(new_row, new_col):
                neighbors.append(
                    (new_row, new_col)
                )

        return neighbors

    def count_cells(self, cell_type):
        return sum(
            row.count(cell_type)
            for row in self.cells
        )
