"""Threshold tests for the face anchor arithmetic.

These run without Blender on purpose. The anchor used to live inside each verifier's main(),
which imports bpy, so the only way to test it was a full render over a 6 MB scene, and the
tests ended up pinning printed output instead. Printed output is produced whether or not the
asserts around it run, so deleting the door assertion once left the whole suite green. These
tests exercise the numbers directly.
"""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

spec = importlib.util.spec_from_file_location(
    'face_anchor', REPO / 'scripts/blender/face_anchor.py')
if spec is None or spec.loader is None:
    raise RuntimeError('Cannot load the face anchor module')
anchor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(anchor)

IN_M = anchor.IN_M
# A synthetic block 100 in wide (S/N) by 50 in deep (E/W).
BOUNDS = (0.0, 100 * IN_M, 0.0, 50 * IN_M)


def point(face, x, z):
    """Drawing coordinates to world space: S runs +X, N runs -X, E runs +Y, W runs -Y."""
    if face == 'S':
        return (x * IN_M, 0.0, z * IN_M)
    if face == 'N':
        return ((100 - x) * IN_M, 50 * IN_M, z * IN_M)
    if face == 'E':
        return (100 * IN_M, x * IN_M, z * IN_M)
    return (0.0, (50 - x) * IN_M, z * IN_M)


def window_opening(face, left, width=24.0):
    return {'face': face, 'rect': [left, 0.0, left + width, 54.0]}


def door_opening(face, left, width=42.0):
    return {'face': face, 'rect': [left, 0.0, left + width, 90.0]}


class WindowAnchor(unittest.TestCase):
    def setUp(self):
        self.frames = {'S': [(10 * IN_M, 34 * IN_M)], 'E': [], 'N': [], 'W': []}

    def test_shipped_mapping_lands_on_the_frame(self):
        hits = anchor.window_hits([window_opening('S', 10)], self.frames, point, BOUNDS)
        self.assertEqual(hits['S'], 1)

    def test_mirrored_mapping_lands_on_nothing(self):
        hits = anchor.window_hits([window_opening('S', 10)], self.frames, point, BOUNDS,
                                  mirrored=True)
        self.assertEqual(hits['S'], 0)

    def test_a_six_inch_shift_breaks_the_match(self):
        """The tolerance must be tight enough that a real placement shift is caught."""
        hits = anchor.window_hits([window_opening('S', 16)], self.frames, point, BOUNDS)
        self.assertEqual(hits['S'], 0)

    def test_widening_the_tolerance_admits_the_mirror(self):
        """Proves the reject-the-mirror behaviour comes from the threshold, not from luck."""
        hits = anchor.window_hits([window_opening('S', 10)], self.frames, point, BOUNDS,
                                  mirrored=True, tolerance=200 * IN_M)
        self.assertEqual(hits['S'], 1)

    def test_only_24_in_openings_are_counted(self):
        hits = anchor.window_hits([window_opening('S', 10, width=36)], self.frames, point, BOUNDS)
        self.assertEqual(hits['S'], 0)


class DoorAnchor(unittest.TestCase):
    def setUp(self):
        # A door leaf narrower than its opening, as in the FBX: 40-in span for a 42-in opening.
        self.doors = {'S': [(21 * IN_M, 61 * IN_M)], 'E': [], 'N': [], 'W': []}

    def test_centre_match_is_insensitive_to_a_frame_reveal(self):
        hits = anchor.door_hits([door_opening('S', 20)], self.doors, point, BOUNDS)
        self.assertEqual(hits['S'], 1)

    def test_mirrored_mapping_lands_on_nothing(self):
        hits = anchor.door_hits([door_opening('S', 20)], self.doors, point, BOUNDS, mirrored=True)
        self.assertEqual(hits['S'], 0)

    def test_a_six_inch_shift_breaks_the_match(self):
        hits = anchor.door_hits([door_opening('S', 26)], self.doors, point, BOUNDS)
        self.assertEqual(hits['S'], 0)

    def test_widening_the_centre_tolerance_admits_the_mirror(self):
        hits = anchor.door_hits([door_opening('S', 20)], self.doors, point, BOUNDS,
                                mirrored=True, centre_tolerance=200 * IN_M)
        self.assertEqual(hits['S'], 1)

    def test_window_width_openings_are_not_treated_as_doors(self):
        hits = anchor.door_hits([window_opening('S', 20)], self.doors, point, BOUNDS)
        self.assertEqual(hits['S'], 0)


class SymmetryReport(unittest.TestCase):
    def test_a_mirror_image_pair_is_reported_as_unanchorable(self):
        openings = [door_opening('S', 10), door_opening('S', 48)]
        self.assertEqual(anchor.symmetric_faces(openings, BOUNDS), ['S'])

    def test_a_single_door_is_anchorable(self):
        self.assertEqual(anchor.symmetric_faces([door_opening('S', 20)], BOUNDS), [])

    def test_an_asymmetric_pair_is_anchorable(self):
        openings = [door_opening('S', 10), door_opening('S', 40)]
        self.assertEqual(anchor.symmetric_faces(openings, BOUNDS), [])


class Enforcement(unittest.TestCase):
    """require_anchor is the call the verifier makes; if it cannot fail it protects nothing."""

    def setUp(self):
        self.windows={'S': 1, 'E': 0, 'N': 0, 'W': 0}
        self.frames={'S': [(0, 1)], 'E': [], 'N': [], 'W': []}
        self.doors={'S': [(0, 1)], 'E': [], 'N': [], 'W': []}

    def call(self, **over):
        args=dict(found_windows=dict(self.windows),windows_expected={'S': 1},
                  frames=self.frames,frames_expected={'S': 1},
                  mirrored_windows={'S': 0, 'E': 0, 'N': 0, 'W': 0},
                  found_doors={'S': 0, 'E': 0, 'N': 0, 'W': 0},
                  doors=self.doors,
                  doors_expected={},
                  mirrored_doors={'S': 0, 'E': 0, 'N': 0, 'W': 0},
                  unanchored=[],expected_unanchored=[])
        args.update(over)
        return anchor.require_anchor(**args)

    def test_the_happy_path_returns_unanchored(self):
        self.assertEqual(self.call(unanchored=['E'],expected_unanchored=['E']),['E'])

    def test_missing_window_match_raises(self):
        with self.assertRaises(AssertionError):
            self.call(found_windows={'S': 0, 'E': 0, 'N': 0, 'W': 0})

    def test_mirrored_window_hit_raises(self):
        with self.assertRaises(AssertionError):
            self.call(mirrored_windows={'S': 1, 'E': 0, 'N': 0, 'W': 0})

    def test_missing_door_object_raises(self):
        with self.assertRaises(AssertionError):
            self.call(doors_expected={'S': 1},doors={'S': [], 'E': [], 'N': [], 'W': []})

    def test_frame_count_mismatch_raises(self):
        """Isolates the frame-count guard: the fixture above never disagrees with frames."""
        with self.assertRaises(AssertionError):
            self.call(frames_expected={'S': 2})

    def test_door_count_mismatch_raises(self):
        """Isolates the door-object count guard from the anchor-miss guard: found_doors still
        agrees with doors_expected here, so only the count guard can fire."""
        with self.assertRaises(AssertionError):
            self.call(doors_expected={'S': 1},doors={'S': [], 'E': [], 'N': [], 'W': []},
                      found_doors={'S': 1, 'E': 0, 'N': 0, 'W': 0})

    def test_door_anchor_miss_raises(self):
        with self.assertRaises(AssertionError):
            self.call(doors_expected={'S': 1},found_doors={'S': 0, 'E': 0, 'N': 0, 'W': 0},doors={'S': [(0, 1)], 'E': [], 'N': [], 'W': []})

    def test_mirrored_door_hit_raises(self):
        with self.assertRaises(AssertionError):
            self.call(mirrored_doors={'S': 1, 'E': 0, 'N': 0, 'W': 0})

    def test_unexpected_unanchored_face_raises(self):
        with self.assertRaises(AssertionError):
            self.call(unanchored=['S'],expected_unanchored=[])


class FaceGeometry(unittest.TestCase):
    def test_short_faces_run_along_y(self):
        self.assertEqual(anchor.in_plane_axis('E'), 1)
        self.assertEqual(anchor.in_plane_axis('W'), 1)
        self.assertEqual(anchor.in_plane_axis('S'), 0)
        self.assertEqual(anchor.in_plane_axis('N'), 0)

    def test_area_span_follows_the_face(self):
        self.assertEqual(anchor.area_span('S', BOUNDS), (0.0, 100 * IN_M))
        self.assertEqual(anchor.area_span('W', BOUNDS), (0.0, 50 * IN_M))


if __name__ == '__main__':
    unittest.main()
