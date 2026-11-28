"""Planar geometry in metres. Ownership: Evan."""

import math

from faultline.models import World


def wrap(angle: float) -> float:
    return (angle + math.pi) % (2 * math.pi) - math.pi


def collides(x: float, y: float, radius: float, world: World) -> bool:
    if x <= radius or y <= radius or x >= world.width - radius or y >= world.height - radius:
        return True
    for o in world.obstacles:
        dx = max(o.x - x, 0, x - o.x - o.width)
        dy = max(o.y - y, 0, y - o.y - o.height)
        if dx * dx + dy * dy <= radius * radius:
            return True
    return False


def segment_box(
    x: float, y: float, dx: float, dy: float, box: tuple[float, float, float, float], maximum: float
) -> float:
    """Slab intersection, including rays starting inside a rectangle."""
    near, far = 0.0, maximum
    for origin, delta, low, high in ((x, dx, box[0], box[2]), (y, dy, box[1], box[3])):
        if abs(delta) < 1e-12:
            if not low <= origin <= high:
                return maximum
        else:
            a, b = (low - origin) / delta, (high - origin) / delta
            near, far = max(near, min(a, b)), min(far, max(a, b))
            if near > far:
                return maximum
    return near


def raycast(x: float, y: float, angle: float, maximum: float, world: World) -> float:
    dx, dy = math.cos(angle), math.sin(angle)
    walls = []
    if abs(dx) > 1e-12:
        walls.append(((world.width if dx > 0 else 0) - x) / dx)
    if abs(dy) > 1e-12:
        walls.append(((world.height if dy > 0 else 0) - y) / dy)
    result = min(maximum, *walls)
    for o in world.obstacles:
        result = min(
            result, segment_box(x, y, dx, dy, (o.x, o.y, o.x + o.width, o.y + o.height), maximum)
        )
    return max(0.0, result)


def swept_collision(
    start: tuple[float, float], end: tuple[float, float], radius: float, world: World
) -> bool:
    """Conservative continuous segment sweep against radius-expanded rectangles.

    Square expansion rounds *outward*: near corners it can report a contact up
    to (sqrt(2)-1)*radius early, but cannot skip thin obstacles between endpoints.
    """
    if collides(*start, radius, world) or collides(*end, radius, world):
        return True
    dx, dy = end[0] - start[0], end[1] - start[1]
    for o in world.obstacles:
        if (
            segment_box(
                *start,
                dx,
                dy,
                (o.x - radius, o.y - radius, o.x + o.width + radius, o.y + o.height + radius),
                1.0,
            )
            < 1.0
        ):
            return True
    return False
