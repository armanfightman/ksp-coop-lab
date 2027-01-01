"""Invented part numbers, empty tanks, no game files."""
import struct
from types import SimpleNamespace
import unittest
import uuid

from flightlab.checkpoint import HEADER, encode_packets, geometry, invariant, packets, prove

NONCE = uuid.UUID(int=42)


class Actions:
    def child(self, key):
        return self

    def value(self, key):
        return "False"


def fixture():
    ids = [str(uuid.UUID(int=i)) for i in (1, 2)]
    state = SimpleNamespace(ut=2, ids=ids, ships={}, summary={})
    frames = []
    for index, name in enumerate(ids):
        parts = [(p, p + 100, "test", p) for p in range(1 + index * 4, 5 + index * 4)]
        state.ships[name] = Actions()
        state.summary[name] = dict(parts=parts, resources=[])
        frame = HEADER.pack(NONCE.bytes_le, 8, 100, 2, 1, state.ut)
        frame += struct.pack("<16s13d7f4BfB", uuid.UUID(name).bytes_le, 700000 + 10 * index,
                             0, 0, -index, *([0] * 15), 1, 0, 0, 0, 0, 0, 4)
        for part, persistent, _, _ in parts:
            frame += struct.pack("<3I7fB", part, persistent, 0, *([0] * 6), 1, 0)
        frame += struct.pack("<3dfB", 0, 0, 0, .02, 4)
        for part, *_ in parts:
            frame += struct.pack("<I3d3f", part, *([0] * 6))
        frames.append(frame)
    return state, frames


class Checkpoint(unittest.TestCase):
    def test_two_solvers(self):
        state, frames = fixture()
        self.assertEqual(prove(state, encode_packets(frames), NONCE.hex, 2, 100), (10, -1))

    def test_reject_wrong_boundary(self):
        state, frames = fixture()
        for packet, nonce, epoch, step in (
            (frames[::-1], NONCE.hex, 2, 100), (frames, uuid.UUID(int=1).hex, 2, 100),
            (frames, NONCE.hex, 3, 100), (frames, NONCE.hex, 2, 99),
            ([frames[0][:-161] + bytes([3]) + frames[0][-160:-40], frames[1]], NONCE.hex, 2, 100)
        ):
            with self.assertRaises(ValueError):
                prove(state, encode_packets(packet), nonce, epoch, step)

    def test_truncated_envelope(self):
        _, frames = fixture()
        for raw in (b"", b"\x01", encode_packets(frames)[:-1], encode_packets(frames) + b"x"):
            with self.assertRaises(ValueError):
                packets(raw)

    def test_zero_distance(self):
        with self.assertRaises(ValueError):
            geometry([0] * 6, [0] * 6)

    def test_new_identity_after_split(self):
        shared = dict(parts=[1, 2], people=[1, 2], fuel={(1, "MonoPropellant"): 2})
        docked = SimpleNamespace(ut=1, ids=("first",), **shared)
        split = SimpleNamespace(ut=2, ids=("first", "child"), **shared)
        invariant(docked, split, "SPLIT", {"first", "retired"})
        with self.assertRaises(ValueError):
            invariant(docked, split, "SPLIT", {"first", "child"})
