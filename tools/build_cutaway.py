"""Add instructional equipment and animated power traces to the supplied Qashqai GLB."""
import json
import math
import struct
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "static/qashqai-glory.glb"
DESTINATION = ROOT / "static/qashqai-xray.glb"


def read_glb(path):
    with path.open("rb") as stream:
        magic, version, _ = struct.unpack("<4sII", stream.read(12))
        assert (magic, version) == (b"glTF", 2)
        size, kind = struct.unpack("<I4s", stream.read(8))
        assert kind == b"JSON"
        document = json.loads(stream.read(size))
        size, kind = struct.unpack("<I4s", stream.read(8))
        assert kind == b"BIN\0"
        return document, bytearray(stream.read(size))


class Scene:
    def __init__(self, path):
        self.document, self.data = read_glb(path)
        self.triangles = defaultdict(list)
        self.materials = {}
        self.roots = self.document["scenes"][self.document.get("scene", 0)]["nodes"]
        self.exterior_roots = tuple(self.roots)

    def material(self, name, rgba, metal=0.0, rough=0.45, emission=None):
        material = {
            "name": f"T36_{name}",
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba, "metallicFactor": metal, "roughnessFactor": rough
            },
        }
        if emission is not None:
            material.update(emissiveFactor=emission, alphaMode="BLEND")
            material["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": 2.1}}
        self.materials[name] = len(self.document["materials"])
        self.document["materials"].append(material)

    def triangle(self, material, a, b, c):
        a, b, c = map(np.asarray, (a, b, c))
        normal = np.cross(b - a, c - a)
        magnitude = np.linalg.norm(normal)
        if magnitude:
            self.triangles[material].extend((point, normal / magnitude) for point in (a, b, c))

    def quad(self, material, a, b, c, d):
        self.triangle(material, a, b, c)
        self.triangle(material, a, c, d)

    def box(self, material, center, size):
        center = np.asarray(center)
        half = np.asarray(size) / 2
        corners = [center + half * offset for offset in (
            (-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
            (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1),
        )]
        for face in ((0,3,2,1), (4,5,6,7), (0,1,5,4), (3,7,6,2), (0,4,7,3), (1,2,6,5)):
            self.quad(material, *(corners[index] for index in face))

    def cylinder(self, material, start, end, radius, sides=24):
        start, end = np.asarray(start), np.asarray(end)
        direction = end - start
        direction /= np.linalg.norm(direction)
        reference = (0,1,0) if abs(direction[1]) < .9 else (1,0,0)
        u = np.cross(direction, reference)
        u *= radius / np.linalg.norm(u)
        v = np.cross(direction, u)
        ring = [u * math.cos(a) + v * math.sin(a)
                for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        for i, current in enumerate(ring):
            following = ring[(i + 1) % sides]
            self.quad(material, start+current, start+following, end+following, end+current)
            self.triangle(material, start, start+following, start+current)
            self.triangle(material, end, end+current, end+following)

    def accessor(self, data, kind, target=None):
        data = np.asarray(data, dtype="<f4")
        self.data.extend(b"\0" * (-len(self.data) % 4))
        span = {"buffer": 0, "byteOffset": len(self.data), "byteLength": data.nbytes}
        if target:
            span["target"] = target
        views = self.document["bufferViews"]
        index = len(views)
        views.append(span)
        self.data.extend(data.tobytes())
        accessors = self.document["accessors"]
        accessors.append({
            "bufferView": index, "componentType": 5126, "count": len(data), "type": kind,
            "min": np.atleast_1d(data.min(axis=0)).tolist(),
            "max": np.atleast_1d(data.max(axis=0)).tolist(),
        })
        return len(accessors) - 1

    def mesh(self, name):
        primitives = []
        for material, vertices in self.triangles.items():
            points, normals = zip(*vertices)
            primitives.append({
                "attributes": {"POSITION": self.accessor(points, "VEC3", 34962),
                               "NORMAL": self.accessor(normals, "VEC3", 34962)},
                "material": self.materials[material],
            })
        self.triangles.clear()
        self.document["meshes"].append({"name": name, "primitives": primitives})
        return len(self.document["meshes"]) - 1

    def node(self, name, mesh, translation=None):
        node = {"name": name, "mesh": mesh}
        if translation is not None:
            node["translation"] = list(translation)
        nodes = self.document["nodes"]
        self.roots.append(len(nodes))
        nodes.append(node)
        return len(nodes) - 1

    def read_accessor(self, index):
        accessor = self.document["accessors"][index]
        view = self.document["bufferViews"][accessor["bufferView"]]
        dtype = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[accessor["componentType"]])
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[accessor["type"]]
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return np.ndarray(
            (accessor["count"], width), dtype=dtype, buffer=self.data, offset=offset,
            strides=(view.get("byteStride", dtype.itemsize * width), dtype.itemsize),
        ).copy()

    def arrow(self, material):
        # The arrow's local +Y direction is aligned to the cable tangent at each animation key.
        self.cylinder(material, (0,-.009,0), (0,.001,0), .0025, 12)
        ring = [np.array((.006*math.cos(a), .0005, .006*math.sin(a)))
                for a in np.linspace(0, math.tau, 16, endpoint=False)]
        for index, point in enumerate(ring):
            following = ring[(index+1) % len(ring)]
            self.triangle(material, point, (0,.012,0), following)
            self.triangle(material, (0,.0005,0), point, following)

    def write(self, path):
        self.document["buffers"][0]["byteLength"] = len(self.data)
        manifest = json.dumps(self.document, separators=(",", ":")).encode()
        manifest += b" " * (-len(manifest) % 4)
        with path.open("wb") as stream:
            stream.write(struct.pack("<4sII", b"glTF", 2, 28 + len(manifest) + len(self.data)))
            stream.write(struct.pack("<I4s", len(manifest), b"JSON"))
            stream.write(manifest)
            stream.write(struct.pack("<I4s", len(self.data), b"BIN\0"))
            stream.write(self.data)


def roll_source_wheels(scene):
    """Reparent the four original wheel assemblies under their hub pivots."""
    nodes = scene.document["nodes"]
    meshes = scene.document["meshes"]
    materials = scene.document["materials"]
    wheels = []
    wheel_materials = {}

    def separate_wheel_materials(index):
        node = nodes[index]
        if "mesh" in node:
            mesh = deepcopy(meshes[node["mesh"]])
            for primitive in mesh["primitives"]:
                original_index = primitive["material"]
                if original_index not in wheel_materials:
                    material = deepcopy(materials[original_index])
                    material["name"] = "T36_wheel_" + material["name"]
                    wheel_materials[original_index] = len(materials)
                    materials.append(material)
                primitive["material"] = wheel_materials[original_index]
            node["mesh"] = len(meshes)
            meshes.append(mesh)
        for child in node.get("children", []):
            separate_wheel_materials(child)

    def visit(index, parent, transform):
        node = nodes[index]
        world = transform @ np.array(node.get("matrix", np.eye(4).flatten())).reshape(4,4).T
        if node.get("name", "").startswith("lungu18a"):
            tires = []
            for group in node["children"]:
                for child in nodes[group].get("children", []):
                    mesh_node = nodes[child]
                    if "mesh" not in mesh_node:
                        continue
                    for primitive in meshes[mesh_node["mesh"]]["primitives"]:
                        if materials[primitive["material"]]["name"] != "luntaiB":
                            continue
                        tire_matrix = world
                        for source in (nodes[group], mesh_node):
                            tire_matrix = tire_matrix @ np.array(source.get("matrix", np.eye(4).flatten())).reshape(4,4).T
                        xyz = scene.read_accessor(primitive["attributes"]["POSITION"])
                        tires.extend(xyz @ tire_matrix[:3,:3].T + tire_matrix[:3,3])
            tire_points = np.asarray(tires)
            pivot = (tire_points.min(axis=0) + tire_points.max(axis=0)) / 2
            wheels.append((index, parent, world, pivot))
        for child in node.get("children", []):
            visit(child, index, world)

    for root in scene.exterior_roots:
        visit(root, None, np.eye(4))

    if len(wheels) != 4:
        raise ValueError("Expected four wheel assemblies in the provided Qashqai")

    animation = {"name":"T36 wheel roll","samplers":[],"channels":[]}
    times = np.linspace(0,1,17)
    angle = times * math.tau / 2
    rotation = np.column_stack((np.sin(angle),np.zeros((len(times),2)),np.cos(angle)))
    tracks = {"input":scene.accessor(times,"SCALAR"),"output":scene.accessor(rotation,"VEC4"),"interpolation":"LINEAR"}
    animation["samplers"].append(tracks)
    for index, parent, world, pivot in wheels:
        nodes[parent]["children"].remove(index)
        separate_wheel_materials(index)
        world[:3,3] -= pivot
        nodes[index]["matrix"] = world.T.flatten().tolist()
        wrapper = len(nodes)
        nodes.append({"name":f"T36 wheel hub {wrapper}", "children":[index], "translation":pivot.tolist()})
        scene.roots.append(wrapper)
        animation["channels"].append({"sampler":0,"target":{"node":wrapper,"path":"rotation"}})
    scene.document["animations"].append(animation)


def battery(scene):
    scene.box("part_case", (0,.048,-.084), (.139,.023,.110))
    scene.box("part_edge", (0,.060,-.084), (.146,.008,.115))
    for x in (-.045,-.015,.015,.045):
        for z in (-.112,-.059):
            scene.box("part_battery", (x,.066,z), (.025,.011,.045))
            scene.box("part_trim", (x,.072,z+.012), (.022,.002,.004))
    for x in (-.072,.072):
        scene.box("part_case", (x,.060,-.084), (.005,.013,.114))
    scene.box("part_connector", (0,.062,-.021), (.030,.015,.016))
    scene.node("T36 HV battery enclosure and modules", scene.mesh("T36 Battery"))


def drive_unit(scene):
    """Represent the electric drive with one compact housing."""
    y, z = .075, .178
    scene.box("part_case", (-.040,.048,z), (.071,.010,.056))
    scene.cylinder("part_alloy", (-.064,y,z), (-.014,y,z), .0175, 36)
    scene.cylinder("part_edge", (-.021,y,z), (-.010,y,z), .0175, 32)
    scene.cylinder("part_blue", (-.069,y,z), (-.057,y,z), .0175, 32)
    scene.cylinder("part_trim", (-.075,y,z), (-.066,y,z), .0075, 24)
    for angle in np.linspace(0, math.tau, 14, endpoint=False):
        yy, zz = y+.017*math.cos(angle), z+.017*math.sin(angle)
        scene.cylinder("part_trim", (-.058,yy,zz), (-.021,yy,zz), .0011, 6)
    scene.box("part_edge", (-.041,.093,z), (.028,.007,.028))
    scene.box("part_connector", (-.041,.099,.183), (.017,.008,.012))
    scene.box("part_connector", (-.031,.099,.166), (.012,.008,.009))
    scene.node("T36 electric drive unit", scene.mesh("T36 single motor housing"))


def inverter(scene):
    scene.box("part_inverter", (-.041,.105,.102), (.068,.020,.050))
    scene.box("part_case", (-.041,.113,.102), (.071,.006,.053))
    for x in np.linspace(-.068,-.014,8):
        scene.box("part_trim", (x,.119,.100), (.003,.006,.040))
    scene.box("part_connector", (-.041,.102,.130), (.026,.012,.012))
    scene.box("part_connector", (-.013,.099,.082), (.018,.012,.012))
    scene.node("T36 traction inverter with heat sink", scene.mesh("T36 Inverter"))


def petrol_engine(scene):
    # Fit the block below the source hood while keeping the shaft centerline.
    x, front = .047, .178
    scene.box("engine_oil_pan", (x,.060,front), (.036,.013,.047))
    scene.box("engine_block", (x,.074,front), (.044,.022,.052))
    scene.box("engine_head", (x,.087,front), (.046,.011,.054))
    scene.box("engine_cover", (x,.095,front), (.041,.009,.048))
    for z in (.162,.178,.194):
        scene.box("engine_head", (x-.010,.100,z), (.011,.004,.010))
        scene.cylinder("engine_collar", (x+.009,.099,z), (x+.009,.105,z), .004, 16)
        scene.cylinder("engine_detail", (x+.022,.078,z), (x+.028,.078,z), .0033, 10)
    for z in (.155,.201):
        scene.box("engine_oil_pan", (x,.054,z), (.045,.007,.008))
    scene.cylinder("engine_detail", (.020,.075,front), (.027,.075,front), .010, 24)
    scene.node("T36 separate three-cylinder petrol engine", scene.mesh("T36 petrol engine"))

    shaft = (.005,.075,front)
    scene.cylinder("engine_cover", (-.018,0,0), (.018,0,0), .006, 20)
    for offset in (-.014, .014):
        scene.cylinder("engine_collar", (offset-.0025,0,0), (offset+.0025,0,0), .009, 20)
    # An asymmetric high-contrast stripe makes the rotation easy to follow.
    scene.box("engine_stripe", (0,.0065,0), (.022,.003,.007))
    scene.box("engine_collar", (.002,0,.0065), (.017,.005,.003))
    node = scene.node("T36 spinning engine-generator coupling", scene.mesh("T36 rotating coupling"), shaft)
    times = np.linspace(0, 1, 17)
    angle = times * math.pi
    keys = np.column_stack((np.sin(angle), np.zeros((len(times), 2)), np.cos(angle)))
    scene.document.setdefault("animations", []).append({
        "name": "T36 mechanical coupling",
        "samplers": [{"input": scene.accessor(times, "SCALAR"),
                      "output": scene.accessor(keys, "VEC4"), "interpolation": "LINEAR"}],
        "channels": [{"sampler": 0, "target": {"node": node, "path": "rotation"}}],
    })


def path_pose(points, length_stops, progress):
    length = progress * length_stops[-1]
    index = min(len(points)-2, max(0, np.searchsorted(length_stops, length, side="right")-1))
    direction = (points[index+1] - points[index]) / (length_stops[index+1]-length_stops[index])
    position = points[index] + direction*(length-length_stops[index])
    # Quaternion rotating the arrow's local Y axis to the direction of travel.
    if direction[1] < -.9999:
        quaternion = np.array([1,0,0,0])
    else:
        quaternion = np.array([direction[2],0,-direction[0],1+direction[1]])
        quaternion /= np.linalg.norm(quaternion)
    return position, quaternion


def traces(scene):
    paths = {
        "battery": [(0,.081,-.019), (0,.084,.043), (-.008,.086,.053), (-.013,.111,.080)],
        "generator": [(-.031,.105,.166), (-.019,.116,.145), (.008,.122,.124), (.009,.121,.097), (-.013,.111,.080)],
        "motor": [(-.042,.117,.124), (-.052,.112,.140), (-.053,.111,.167), (-.041,.100,.180)],
    }
    for branch, path in paths.items():
        for start, end in zip(path, path[1:]):
            scene.cylinder("path_"+branch, start, end, .0031, sides=12)
        scene.node("T36 "+branch+" cable", scene.mesh("T36 "+branch+" cable"))
    clip = {"name": "T36 energy arrows", "samplers": [], "channels": []}
    channels = (
        ("battery_out", "battery", False, 3), ("battery_in", "battery", True, 3),
        ("generator", "generator", False, 2), ("motor_out", "motor", False, 2), ("motor_in", "motor", True, 2),
    )
    for name, branch, reverse, count in channels:
        points = np.asarray(paths[branch])
        if reverse:
            points = points[::-1]
        lengths = np.insert(np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1)),0,0)
        scene.arrow("flow_"+name)
        mesh = scene.mesh(f"T36 {name} arrow")
        for index in range(count):
            phase = .09 + index/count
            wrap = 1-phase
            samples = sorted(set(np.linspace(0,1,65).tolist() + [wrap-.0001,wrap+.0001]))
            poses = [path_pose(points,lengths,(t+phase) % 1) for t in samples]
            coordinates, rotations = zip(*poses)
            node = scene.node(f"T36 {name} arrow {index}",mesh,coordinates[0])
            scene.document["nodes"][node]["rotation"] = rotations[0].tolist()
            time_index = scene.accessor(np.asarray(samples)*1.6,"SCALAR")
            for property_name, values, kind in (
                ("translation", coordinates,"VEC3"), ("rotation", rotations,"VEC4"),
            ):
                clip["channels"].append({"sampler":len(clip["samplers"]),
                                         "target":{"node":node,"path":property_name}})
                clip["samplers"].append({"input":time_index,"output":scene.accessor(values,kind),
                                         "interpolation":"LINEAR"})
    scene.document.setdefault("animations", []).append(clip)


def main():
    scene = Scene(SOURCE)
    for name, color, metal, roughness in (
        ("part_alloy", [.31,.38,.44,1], .7,.36),
        ("part_case", [.039,.057,.073,1], .30,.50),
        ("part_edge", [.12,.22,.26,1], .54,.44),
        ("part_battery", [.07,.46,.37,1], .43,.40),
        ("part_inverter", [.085,.28,.48,1], .5,.36),
        ("part_blue", [.08,.31,.52,1], .58,.40),
        ("part_trim", [.57,.64,.68,1], .65,.40),
        ("part_connector", [.80,.23,.058,1], .12,.44),
        ("engine_oil_pan", [.07,.083,.093,1], .38,.52),
        ("engine_block", [.29,.34,.37,1], .70,.46),
        ("engine_head", [.48,.53,.56,1], .59,.41),
        ("engine_cover", [.13,.14,.15,1], .28,.48),
        ("engine_detail", [.36,.28,.21,1], .65,.42),
        ("engine_collar", [.90,.53,.13,1], .50,.34),
    ):
        scene.material(name, color, metal, roughness)
    scene.material("engine_stripe", [1,.78,.33,1], emission=[1,.72,.25])
    scene.document.setdefault("extensionsUsed", []).append("KHR_materials_emissive_strength")
    for branch in ("battery","generator","motor"):
        scene.material("path_"+branch, [.12,.18,.23,1])
    for name, hue in (
        ("generator", [1,.55,.14]), ("battery_out", [.19,1,.72]), ("battery_in", [.73,.35,1]),
        ("motor_out", [.17,.68,1]), ("motor_in", [.73,.35,1]),
    ):
        scene.material(f"flow_{name}", [*hue,0], emission=hue)
    battery(scene)
    drive_unit(scene)
    petrol_engine(scene)
    inverter(scene)
    traces(scene)
    roll_source_wheels(scene)
    scene.write(DESTINATION)
    print(f"{DESTINATION.name}: {DESTINATION.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
