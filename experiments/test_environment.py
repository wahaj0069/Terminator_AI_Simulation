
from world.environment import Environment


def test_environment():
    city = Environment()
    grid = city.grid

    assert grid.rows == 30
    assert grid.cols == 40

    assert grid.count_cells("building") > 0
    assert grid.count_cells("road") > 0
    assert grid.count_cells("sidewalk") > 0
    assert grid.count_cells("park") > 0
    assert grid.count_cells("safe_zone") > 0
    assert grid.count_cells("hazard") == 2

    assert city.is_walkable(3, 3) is False
    assert city.is_walkable(12, 5) is True
    assert city.is_walkable(19, 21) is True
    assert city.is_walkable(19, 38) is True

    assert city.get_tile(3, 3) == "building"
    assert city.get_tile(12, 5) == "road"
    assert city.get_tile(19, 21) == "park"
    assert city.get_tile(19, 38) == "safe_zone"

    assert city.get_location("Hospital") is not None
    assert city.get_location("Police Station") is not None
    assert city.get_location("Safe Zone") is not None

    assert city.get_neighbors(3, 3) == []

    assert city.get_neighbors(12, 5) == [
        (11, 5),
        (13, 5),
        (12, 4),
        (12, 6)
    ]

    print("All environment tests passed!")
    print(f"Grid size: {grid.rows} x {grid.cols}")
    print(f"Total cells: {grid.rows * grid.cols}")
    print(f"Building cells: {grid.count_cells('building')}")
    print(f"Road cells: {grid.count_cells('road')}")
    print(f"Safe zone cells: {grid.count_cells('safe_zone')}")
    print(f"Hazard cells: {grid.count_cells('hazard')}")


if __name__ == "__main__":
    test_environment()
