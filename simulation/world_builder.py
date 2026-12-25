
import numpy as np

from rotorpy.world import World

TERRAIN_OPTIONS = {
    "open_field": "Open Field",
    "urban": "Urban Environment",
    "mountain": "Mountain Terrain",
    "forest": "Forest Environment",
    "windy": "Open Windy Terrain",
    "collision_test": "Obstacle Collision Test"
}

def build_world(waypoints, terrain="open_field"):

    points = np.asarray(waypoints, dtype=float)

    lower = points.min(axis=0) - 5.0
    upper = points.max(axis=0) + 5.0

    xmin, ymin, zmin = lower
    xmax, ymax, zmax = upper

    zmin = min(zmin, -1.0)
    zmax = max(zmax, 8.0)

    cx = float(np.mean(points[:, 0]))
    cy = float(np.mean(points[:, 1]))

    blocks = []

    def add_block(extents, color, label):

        blocks.append({
            "extents": [
                float(value)
                for value in extents
            ],
            "color": color,
            "label": label
        })

    # Ground surface
    add_block(
        [xmin, xmax, ymin, ymax, -1.0, 0.0],
        "#64748b",
        "Ground"
    )

    if terrain == "urban":

        for i in range(3):

            x = cx - 2.0 + i * 2.0
            y = ymax - 2.5

            add_block(
                [
                    x, x + 0.8,
                    y, y + 0.8,
                    0.0, 2.0 + i
                ],
                "#94a3b8",
                f"Building {i + 1}"
            )

    elif terrain == "mountain":

        for i in range(3):

            add_block(
                [
                    xmin + 0.5 + i * 0.5,
                    xmin + 4.5 - i * 0.5,
                    ymax - 4.5 + i * 0.5,
                    ymax - 0.5 - i * 0.5,
                    0.0,
                    1.0 + i
                ],
                "#78716c",
                f"Terrain step {i + 1}"
            )

    elif terrain == "forest":

        for i in range(5):

            x = xmin + 1.0 + i
            y = ymax - 2.0

            add_block(
                [
                    x, x + 0.25,
                    y, y + 0.25,
                    0.0, 2.5
                ],
                "#166534",
                f"Tree obstacle {i + 1}"
            )

    elif terrain == "collision_test":

        midpoint = (
            points[0] + points[1]
        ) / 2.0

        x, y, z = midpoint

        add_block(
            [
                x - 0.15,
                x + 0.15,
                y - 0.15,
                y + 0.15,
                max(0.0, z - 0.5),
                z + 0.5
            ],
            "#dc2626",
            "Test obstacle"
        )

    elif terrain not in ("open_field", "windy"):

        raise ValueError("Unknown terrain")

    world = World({
        "bounds": {
            "extents": [
                float(xmin), float(xmax),
                float(ymin), float(ymax),
                float(zmin), float(zmax)
            ]
        },
        "blocks": blocks
    })

    return world, blocks