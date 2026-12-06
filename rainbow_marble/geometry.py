"""Glass centerlines in design pixels, used for both Chipmunk and drawing."""
import math

CENTERS = (120, 288, 456, 624, 792, 960)
INLET_X = 540
INLET_Y = 298
FAN_START = 450
FAN_END = 1290
OUTLET_Y = 1350
CUP_TOP = 1410
FLOOR_Y = 1610
CUP_HALF_WIDTH = 68
WALL_RADIUS = 2.5
TUBE_HALF_WIDTH = 35


def _spread(y):
    u = min(1.0, max(0.0, (y-FAN_START)/(FAN_END-FAN_START)))
    return u*u*(3-2*u)


def lane_x(color, y):
    return INLET_X + (CENTERS[color]-INLET_X)*_spread(y)


def lane_slope(color, y):
    u = min(1.0, max(0.0, (y-FAN_START)/(FAN_END-FAN_START)))
    return (CENTERS[color]-INLET_X)*6*u*(1-u)/(FAN_END-FAN_START)


def _outer(side):
    color = 0 if side < 0 else len(CENTERS)-1
    ys = [*range(INLET_Y, OUTLET_Y, 8), OUTLET_Y]
    return tuple((lane_x(color, y)+side*(TUBE_HALF_WIDTH +
                  12*max(0.0, 1-(y-INLET_Y)/65)**2), y) for y in ys)


def _divider(left):
    # A rounded physical tip splits each pair of paths once both fit a marble.
    # The tapered insert opens into black space between two individual tubes.
    ys = [*range(FAN_START, OUTLET_Y, 8), OUTLET_Y]
    tip = next(y for y in ys if lane_x(left+1, y)-lane_x(left, y) >= 2*TUBE_HALF_WIDTH)
    ys = [y for y in ys if y > tip]
    mid = ((lane_x(left, tip)+lane_x(left+1, tip))/2, tip)
    return (tuple((lane_x(left, y)+TUBE_HALF_WIDTH, y) for y in reversed(ys)) +
            (mid,) + tuple((lane_x(left+1, y)-TUBE_HALF_WIDTH, y) for y in ys))


TUBE_WALLS = (_outer(-1), _outer(1), *(_divider(i) for i in range(len(CENTERS)-1)))


def _cup(cx):
    # Fillet both floor corners. The same open U is used as the physical wall.
    radius = 12
    left, right = cx-CUP_HALF_WIDTH, cx+CUP_HALF_WIDTH
    path = [(left, CUP_TOP)]
    for x0, start in ((left+radius, 180), (right-radius, 90)):
        for angle in range(start, start-91, -15):
            a = math.radians(angle)
            path.append((x0+radius*math.cos(a), FLOOR_Y-radius+radius*math.sin(a)))
    return tuple(path+[(right, CUP_TOP)])


CUP_WALLS = tuple(_cup(cx) for cx in CENTERS)
