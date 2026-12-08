"""Check the generated guide geometry and direction tracks shipped with the app."""
from pathlib import Path

import numpy as np

from tools.build_cutaway import Scene, path_pose


ROOT = Path(__file__).resolve().parents[1]


def rotate_up(q):
    x, y, z, w = q
    return np.array((2*(x*y - z*w), 1-2*(x*x+z*z), 2*(y*z+x*w)))


def test_pose_aligns_arrow_with_either_direction_of_travel():
    route = np.array([(0,.05,-.1), (0,.05,0), (0,.05,.1)])
    stops = np.array([0,.1,.2])
    for points, expected in ((route, (0,0,1)), (route[::-1], (0,0,-1))):
        _, rotation = path_pose(points, stops, .33)
        np.testing.assert_allclose(rotate_up(rotation), expected, atol=1e-7)


def test_shipped_glb_keeps_complete_body_and_single_motor_housing():
    scene = Scene(ROOT / "static/qashqai-xray.glb")
    source = Scene(ROOT / "static/qashqai-glory.glb")
    assert scene.roots[0] == source.roots[0]
    original_meshes = source.document["meshes"]
    assert scene.document["meshes"][:len(original_meshes)] == original_meshes
    units = [node for node in scene.document["nodes"]
             if node.get("name") == "T36 electric drive unit"]
    assert len(units) == 1
    assert scene.document["meshes"][units[0]["mesh"]]["name"] == "T36 single motor housing"

    arrows = next(clip for clip in scene.document["animations"] if clip["name"] == "T36 energy arrows")
    tracks = {}
    for channel in arrows["channels"]:
        target = channel["target"]
        tracks.setdefault(target["node"], set()).add(target["path"])
    assert len(tracks) == 12
    assert all(paths == {"translation", "rotation"} for paths in tracks.values())


def test_original_wheel_assemblies_have_synchronized_hub_tracks():
    scene = Scene(ROOT / "static/qashqai-xray.glb")
    wheels = next(clip for clip in scene.document["animations"] if clip["name"] == "T36 wheel roll")
    assert len(wheels["channels"]) == 4
    for track in wheels["channels"]:
        node = scene.document["nodes"][track["target"]["node"]]
        assert track["target"]["path"] == "rotation"
        assert node["name"].startswith("T36 wheel hub")
        assert scene.document["nodes"][node["children"][0]]["name"].startswith("lungu18a")


def test_petrol_engine_replaces_right_hand_cylinder_and_couples_to_motor_housing():
    scene = Scene(ROOT / "static/qashqai-xray.glb")
    nodes = scene.document["nodes"]
    engine = next(node for node in nodes if node.get("name") == "T36 separate three-cylinder petrol engine")
    unit = next(node for node in nodes if node.get("name") == "T36 electric drive unit")
    assert engine["mesh"] != unit["mesh"]

    shaft = next(i for i, node in enumerate(nodes) if node.get("name") == "T36 spinning engine-generator coupling")
    shaft_x, _, shaft_z = nodes[shaft]["translation"]
    for node, side in ((engine, 1), (unit, -1)):
        mesh = scene.document["meshes"][node["mesh"]]
        positions = np.concatenate([scene.read_accessor(part["attributes"]["POSITION"])
                                    for part in mesh["primitives"]])
        assert np.all(side * (positions[:, 0] - shaft_x) > 0)
        assert positions[:, 2].min() < shaft_z < positions[:, 2].max()
        if node is engine:
            # The compact envelope leaves clearance below the sloping source hood.
            assert positions[:, 0].max() <= .0751
            assert positions[:, 1].max() <= .1051
            assert positions[:, 2].min() >= .1509
            assert positions[:, 2].max() <= .2051

    clip = next(clip for clip in scene.document["animations"] if clip["name"] == "T36 mechanical coupling")
    assert clip["channels"] == [{"sampler": 0, "target": {"node": shaft, "path": "rotation"}}]
    keys = scene.read_accessor(clip["samplers"][0]["output"])
    assert abs(keys[:, 0]).max() > .99
