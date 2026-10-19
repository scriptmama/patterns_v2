"""Face-local anchor arithmetic shared by the Module 2 and Module 3 verifiers.

Why this module exists: the anchor used to live inside each verifier's main(), which imports
bpy, so the only way to test it was to run Blender over a 6 MB .blend. That meant a test could
only pin printed output, and printed output is produced whether or not the asserts around it
run: deleting the door assertion, or widening its tolerance from 2 in to 200 in, left the suite
green. These functions are pure, so the thresholds can be exercised directly.

Coordinate contract: `point(face, x, z)` maps drawing coordinates to world space and is passed
in by the caller, so this module carries no opinion about the face mapping itself.
"""
IN_M = 0.0254

FACES = ('S', 'E', 'N', 'W')
WINDOW_WIDTH_IN = 24.0
WINDOW_TOL_M = 6.35e-3          # 1/4 in: the fit's own frame-dedupe tolerance
DOOR_LOW_IN = 35.75
DOOR_HIGH_IN = 48.25
DOOR_CENTRE_TOL_M = 2 * IN_M    # a door leaf carries a frame reveal


def in_plane_axis(face):
    """The coordinate that runs along the wall: X for the long faces, Y for the short ones."""
    return 0 if face in ('S', 'N') else 1


def area_span(face, bounds):
    x0, x1, y0, y1 = bounds
    return (x0, x1) if in_plane_axis(face) == 0 else (y0, y1)


def dedupe(spans, tolerance=WINDOW_TOL_M):
    """Drop duplicate FBX objects; Revit exports carry coincident copies."""
    seen = []
    for span in spans:
        if not any(abs(span[0] - other[0]) < tolerance
                   and abs(span[1] - other[1]) < tolerance for other in seen):
            seen.append(span)
    return seen


def mirror_span(span, low, high):
    """Reflect a span about the face centre: the wrong-handed mapping."""
    return [low + high - span[1], low + high - span[0]]


def window_hits(openings, frames, point, bounds, mirrored=False,
                tolerance=WINDOW_TOL_M, width_in=WINDOW_WIDTH_IN):
    """Count drawn openings that land on a measured window frame, face by face."""
    hits = {}
    for face in FACES:
        axis = in_plane_axis(face)
        low, high = area_span(face, bounds)
        count = 0
        for opening in openings:
            if opening['face'] != face:
                continue
            if abs((opening['rect'][2] - opening['rect'][0]) - width_in) >= .25:
                continue
            span = sorted((point(face, opening['rect'][0], opening['rect'][1])[axis],
                           point(face, opening['rect'][2], opening['rect'][1])[axis]))
            if mirrored:
                span = mirror_span(span, low, high)
            if any(abs(span[0] - target[0]) < tolerance
                   and abs(span[1] - target[1]) < tolerance for target in frames[face]):
                count += 1
        hits[face] = count
    return hits


def door_hits(openings, doors, point, bounds, mirrored=False,
              centre_tolerance=DOOR_CENTRE_TOL_M,
              low_in=DOOR_LOW_IN, high_in=DOOR_HIGH_IN):
    """Count drawn door-width openings whose centre lands on a measured door object.

    Only position is compared. Width and head height are not: a 42-in opening sits against a
    39-in door leaf, so a span comparison would never match.
    """
    hits = {}
    for face in FACES:
        axis = in_plane_axis(face)
        low, high = area_span(face, bounds)
        count = 0
        for opening in openings:
            if opening['face'] != face:
                continue
            width = opening['rect'][2] - opening['rect'][0]
            if not (low_in <= width <= high_in):
                continue
            centre = (point(face, opening['rect'][0], opening['rect'][1])[axis]
                      + point(face, opening['rect'][2], opening['rect'][1])[axis]) / 2
            if mirrored:
                # Route through the shared helper: when this was inlined, a mutated
                # mirror_span was invisible to every door test.
                centre = mirror_span([centre, centre], low, high)[0]
            if any(abs(centre - (target[0] + target[1]) / 2) < centre_tolerance
                   for target in doors[face]):
                count += 1
        hits[face] = count
    return hits


def symmetric_faces(openings, bounds, low_in=DOOR_LOW_IN, high_in=DOOR_HIGH_IN, tol_in=2.0):
    """Faces whose door centres are mirror images of each other.

    On such a face the mirrored mapping swaps each door for another one, so no door anchor can
    tell the shipped mapping from the mirrored one. Reporting it is the honest alternative to
    asserting a discrimination the data does not support.
    """
    result = []
    for face in FACES:
        centres = [(o['rect'][0] + o['rect'][2]) / 2 for o in openings
                   if o['face'] == face and low_in <= o['rect'][2] - o['rect'][0] <= high_in]
        if not centres:
            continue
        low, high = area_span(face, bounds)
        width_in = (high - low) / IN_M
        if all(any(abs(width_in - c - other) < tol_in for other in centres) for c in centres):
            result.append(face)
    return result


def require_anchor(found_windows, windows_expected, frames, frames_expected,
                   mirrored_windows, found_doors, doors, doors_expected, mirrored_doors,
                   unanchored, expected_unanchored):
    """Fail closed unless every anchor faces the expected way.

    The enforcement lives here, not inline in the verifiers, because inline asserts could not be
    tested: the printed summary is emitted whether or not they run, so deleting them left the
    suite green. Tests call this function directly with wrong numbers and require it to raise.
    """
    for face, count in windows_expected.items():
        if found_windows[face] != count:
            raise AssertionError((face, 'window anchor missed', found_windows[face], count))
        if mirrored_windows[face] != 0:
            raise AssertionError((face, 'mirrored mapping also landed on a window frame'))
    for face, count in frames_expected.items():
        if len(frames[face]) != count:
            raise AssertionError((face, 'world frame count', len(frames[face]), count))
    for face, count in doors_expected.items():
        if len(doors[face]) != count:
            raise AssertionError((face, 'world door count', len(doors[face]), count))
        if found_doors[face] != count:
            raise AssertionError((face, 'door anchor missed', found_doors[face], count))
    for face in FACES:
        if face in unanchored:
            continue
        if mirrored_doors[face] != 0:
            raise AssertionError((face, 'mirrored mapping also landed on a door'))
    if set(unanchored) != set(expected_unanchored):
        raise AssertionError((unanchored, 'unexpected unanchored face(s)'))
    return unanchored
