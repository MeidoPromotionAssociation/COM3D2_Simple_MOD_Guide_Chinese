"""将 COM3D2 的女装菜单及其依赖移植到 KCES2，使用方法见 --help 和第 4 课

Convert COM3D2 women's clothing menus and their dependencies to KCES2
"""
import argparse
import base64
from collections import defaultdict
from fnmatch import fnmatchcase
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from uuid import uuid4
import zlib

import numpy as np


CATEGORIES = {'wear', 'skirt', 'onepiece'}
COMMANDS = {
    'additem': 0, 'color': 5, 'length': 10, 'maskitem': 12,
    'node消去': 13, 'node表示': 14, 'shader': 23, 'tex': 24,
    'アイテム': 27, 'アタッチポイントの設定': 30,
    'テクスチャセット合成': 31, 'テクスチャ合成': 32,
    'テクスチャ変更': 34, 'パーツnode消去': 35, 'パーツnode表示': 36,
    'マテリアル変更': 37, 'リソース参照': 38, '半脱ぎ': 39,
}
HEADERS = {
    'メニューフォルダ', 'name', 'category', 'catno', 'priority', 'setumei',
    'icon', 'icons', 'onclickmenu', 'ver', '消去node設定開始', '消去node設定終了',
}
# KCES2 1.36.5 的 Parts.Material.PropertType 与基础包可直接使用的共用纹理
# Parts.Material.PropertType and shared base textures in KCES2 1.36.5
PROPERTY_NAMES = {
    0: """_MainTex _BumpMap _ToonRamp _ShadowTex _ShadowRateToon _SpecularTex _AnisoTex
          _RenderTex _HiTex _OutlineTex _OutlineToonRamp _SpecularMap _MuscleNormalMap
          _MuscleHeightMap _MultiColTex _NormalMap _MovieSticker _OutlineWidthSampler
          _NyurinTex _ChikubiTex _LightMap _EnvMap _HeightMap _GradationMap _GradationOffsetMap
          _HighlightStretchMap _RimMaskMap""",
    100: """_Color _ShadowColor _RimColor _SpecColor _Emission _ReflectColor _OutlineColor
            _MyLightColor0 _MyLightColor1 _TintColor _2ndHighlightColor""",
    200: """_Shininess _FurLength _OutlineWidth _Cutoff _AnisoOffset _RimPower _RimShift
            _HiRate _HiPow _FloatValue1 _FloatValue2 _FloatValue3 _SetManualRenderQueue
            _MuscleNormalMapFactor _MuscleHeightMapFactor _ShadowToonBlend _ShininessDecal
            _ShininessDecalPow _EnvAlpha _EnvAdd _NormalMapFactor _HeightMapFactor _NyurinAlpha
            _ChikubiAlpha _Cull _SrcBlend _DstBlend _ZWrite _HighlightPosition _HighlightRange
            _HighlightOffsetMapRate _HighlightStretchMapRate _HighlightCameraAngleRate
            _HighlightRate _2ndHighlightRange _2ndHighlightRate _StencilRef _StencilComp
            _StencilPass _StencilFail _StencilZFail""",
}
PROPERTY_IDS = {name: base + i for base, names in PROPERTY_NAMES.items()
                for i, name in enumerate(names.split())}
SHARED_TEXTURES = set("""
    toonblacka1 toonblackm1 toonbluea1 toonbluea2 toonbrowna1 toondressa_shadow
    toondressm_shadow toondressmm_shadow toonface_shadow toonface toongraya1
    toongraym1 toongraymm1 toongreena1 toongreena2 toongreena3 toonnotex
    toonorangea1 toonpinka1 toonpinka2 toonpurplea1 toonpurplem1 toonreda1
    toonreda2 toonredm1 toonredmm1 toonredmmm1 toonsilvera1 toonskin_shadow
    toonskin toonyellowa1 toonyellowa2 toonyellowa3 toonyellowa4
""".split())
TWISTS = {'Uppertwist': 'UpperTwist', 'Uppertwist1': 'UpperTwist',
          'Foretwist': 'ForeTwist', 'Foretwist1': 'ForeTwist',
          'momotwist': 'ThighTwist', 'momotwist2': 'ThighTwist'}


def load_json(path):
    """读取 UTF-8 编辑文件
    Load an editable UTF-8 file"""
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    """保存可读的 JSON，拒绝无效浮点值
    Save readable JSON and reject invalid floating-point values"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
                    encoding='utf-8')


def asset_key(value, extension):
    """把命令中的相对路径或裸文件名统一成小写资源键
    Normalize paths and bare names to lowercase lookup keys"""
    name = value.replace('\\', '/').rsplit('/', 1)[-1].strip().lower()
    if not name.removesuffix(extension) or name in ('.', '..') or ':' in name:
        raise ValueError(f'无效资源名 {value!r}')
    return name if name.endswith(extension) else name + extension


def safe_stem(stem):
    """将含空格、非 ASCII 字符或标点的旧名转换为可区分的资源名
    Encode nonstandard stems with a collision-resistant suffix"""
    clean = re.sub('[^a-z0-9_-]+', '_', stem.lower())[:80]
    if clean == stem:
        return clean
    return clean + '_' + hashlib.sha256(stem.encode()).hexdigest()[:10]


def run_cli(exe, *args):
    """调用 CLI，失败时显示实际命令和错误
    Run the CLI and report the command and diagnostics on failure"""
    result = subprocess.run([exe, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise ValueError(f'{args[0]} {args[1]} 失败\n{result.stdout.strip()}')
    return result.stdout


class Sources:
    """按原文件名查找资源，只在临时目录解码所需原件
    Resolve assets by original filename and decode only requested inputs in staging"""

    def __init__(self, folders, work, exe, game_data):
        """建立可检测重名的散文件索引
        Build a loose-file index that detects name collisions"""
        self.work = work
        self.exe = exe
        self.game_data = game_data
        self.index = defaultdict(list)
        self.archives = {}
        self.decoded = {}
        self.notes = set()
        for folder in folders:
            if not folder.is_dir():
                raise ValueError(f'找不到素材目录 {folder}')
            for path in sorted(folder.rglob('*')):
                if work in path.resolve().parents:
                    continue
                name = path.name.lower()
                if name.endswith(('.menu', '.model', '.mate', '.pmat', '.tex', '.png',
                                  '.menu.json', '.model.json', '.mate.json', '.pmat.json')):
                    if path.is_file():
                        self.index[name].append(path)

    def find(self, key):
        """有多个同名来源时逐字节确认它们相同
        Accept duplicate sources only when their content matches"""
        paths = self.index.get(key, [])
        if not paths:
            return None
        if len(paths) > 1:
            digest = hashlib.sha256(paths[0].read_bytes()).digest()
            for path in paths[1:]:
                if hashlib.sha256(path.read_bytes()).digest() != digest:
                    raise ValueError(f'同名资源内容不同，请缩小输入目录\n{paths[0]}\n{path}')
        return paths[0]

    def archive(self, key, archive):
        """从旧游戏的共用包按文件名提取缺少的依赖
        Extract a missing dependency from a shared legacy archive by name"""
        if not self.game_data:
            return None
        path = self.game_data / archive
        if not path.is_file():
            return None
        if archive not in self.archives:
            listing = run_cli(self.exe, 'listArc', path)
            self.archives[archive] = {line.strip().replace('\\', '/').split('/')[-1].lower()
                                      for line in listing.splitlines()}
        if key not in self.archives[archive]:
            return None
        dest = self.work / 'shared'
        run_cli(self.exe, 'extractArc', path, '--file', key, '-o', dest)
        matches = [p for p in dest.rglob('*') if p.name.lower() == key]
        if len(matches) != 1:
            raise ValueError(f'{archive} 中未能唯一定位 {key}')
        self.index[key] = matches
        return matches[0]

    def decode(self, key, optional=False):
        """优先读取二进制原件，只有 JSON 时直接读取编辑文件
        Prefer the original binary and accept JSON-only inputs"""
        if key in self.decoded:
            return self.decoded[key]
        path = self.find(key)
        json_path = self.find(key + '.json') if path is None else None
        if not path and not json_path and key.endswith('.pmat'):
            path = self.archive(key, 'prioritymaterial.arc')
        if path:
            target = self.work / ('input' + str(len(self.decoded)) + Path(key).suffix)
            shutil.copyfile(path, target)
            run_cli(self.exe, 'convert2json', target)
            json_path = target.with_name(target.name + '.json')
        if not json_path:
            if optional:
                return None
            raise ValueError(f'缺少 {key}，请把原件或对应的 .json 放入素材目录')
        value = load_json(json_path)
        self.decoded[key] = value
        return value


def vec(values, axes='xyz'):
    """把分量转换成带轴名的字典
    Convert components to a dictionary keyed by axis"""
    return {axis: float(value) for axis, value in zip(axes, values, strict=True)}


def components(data, axes):
    """按指定顺序取向量分量
    Read vector components in the requested order"""
    return [data[axis] for axis in axes]


def transform(pos, rot, scale):
    """把本地位置、四元数和缩放组合成矩阵
    Build a local transform from position, quaternion and scale"""
    x, y, z, w = np.asarray(rot) / np.linalg.norm(rot)
    matrix = np.eye(4)
    matrix[:3, :3] = np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
        [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)],
    ]) * scale
    matrix[:3, 3] = pos
    return matrix


def decompose(matrix):
    """把本地矩阵拆成平移、旋转和缩放
    Decompose a local matrix into translation, rotation and scale"""
    scale = np.linalg.norm(matrix[:3, :3], axis=0)
    if np.any(scale < 1e-10):
        raise ValueError('骨骼缩放为零，无法分解本地变换')
    if np.linalg.det(matrix[:3, :3]) < 0:
        scale[0] *= -1
    rotation = matrix[:3, :3] / scale
    # 选择绝对值最大的四元数分量，避免接近 180 度的旋转产生数值误差
    a, b, c = np.diag(rotation)
    values = (1+a-b-c, 1-a+b-c, 1-a-b+c, 1+a+b+c)
    index = np.argmax(values)
    largest = np.sqrt(values[index]) / 2
    div = 4 * largest
    xy, xz, yz = rotation[0, 1] + rotation[1, 0], rotation[0, 2] + rotation[2, 0], rotation[1, 2] + rotation[2, 1]
    wx, wy, wz = rotation[2, 1] - rotation[1, 2], rotation[0, 2] - rotation[2, 0], rotation[1, 0] - rotation[0, 1]
    rot = ((largest, xy/div, xz/div, wx/div), (xy/div, largest, yz/div, wy/div),
           (xz/div, yz/div, largest, wz/div), (wx/div, wy/div, wz/div, largest))[index]
    np.testing.assert_allclose(transform(matrix[:3, 3], rot, scale), matrix, atol=1e-6)
    return vec(matrix[:3, 3]), vec(rot, 'xyzw'), vec(scale)


def skeleton(rows, keys):
    """按骨名整理父子关系、缩放标志和本地变换
    Index parent names, scaling flags and local transforms by bone name"""
    name, parent, flags, pos, rot, scale = keys
    axes = 'XYZ' if name == 'Name' else 'xyz'
    quat_axes = 'XYZW' if name == 'Name' else 'xyzw'
    nodes = {}
    for row in rows:
        if not row[name] or row[name] in nodes:
            raise ValueError(f'骨骼重名或为空 {row[name]!r}')
        if row[parent] >= len(rows):
            raise ValueError(f'骨骼 {row[name]} 的父索引越界')
        parent_name = rows[row[parent]][name] if row[parent] >= 0 else None
        matrix = transform(components(row[pos], axes), components(row[rot], quat_axes),
                           components(row[scale], axes) if row.get(scale) else [1, 1, 1])
        nodes[row[name]] = (parent_name, row[flags], matrix)
    return nodes


def world_matrices(nodes):
    """从父骨到子骨累乘，得到同一坐标系中的骨骼变换
    Accumulate transforms down the hierarchy into a common coordinate space"""
    out = {}
    visiting = set()

    def get(name):
        """取得节点的世界矩阵并缓存结果
        Compute and cache the world matrix of a node"""
        if name in visiting:
            raise ValueError(f'骨骼层级存在循环 {name}')
        if name not in out:
            visiting.add(name)
            parent, _, local = nodes[name]
            out[name] = get(parent) @ local if parent else local
            visiting.remove(name)
        return out[name]

    return {name: get(name) for name in nodes}


def match_twists(old, avatar, old_world, avatar_world, overrides, bound):
    """按同侧同类扭转骨在肢体轴上的位置配对，允许指定对应关系
    Match same-side twist joints along the limb axis, with explicit overrides"""
    alias = {}
    for name in old:
        if name in overrides:
            alias[name] = overrides[name]
            continue
        stem, _, side = name.rpartition('_')
        if name in avatar or stem not in TWISTS or side not in ('L', 'R'):
            continue
        if stem.startswith('Foretwist') and name not in bound:
            continue
        pattern = rf'{TWISTS[stem]}\d+_{side}'
        candidates = [bone for bone in avatar if re.fullmatch(pattern, bone)]
        if not candidates:
            continue
        parent = avatar[candidates[0]][0]
        if parent not in old:
            continue
        position = np.linalg.solve(old_world[parent], old_world[name])[0, 3]

        def distance(bone):
            """比较肢体局部 X 轴上的距离
            Compare distances on the local X axis of the limb"""
            local = np.linalg.solve(avatar_world[parent], avatar_world[bone])
            return abs(local[0, 3] - position)

        alias[name] = min(candidates, key=distance)
    return alias


def make_model(source, avatar, materials, masks, overrides, path):
    """对齐共享骨，保留服装骨及其在静止姿势下的蒙皮位置
    Align shared bones while preserving the garment and its rest-pose skin"""
    old = skeleton(source['Bones'], ('Name', 'ParentIndex', 'HasScale', 'Position', 'Rotation', 'Scale'))
    old_world = world_matrices(old)
    avatar_world = world_matrices(avatar)
    alias = match_twists(old, avatar, old_world, avatar_world, overrides, source['BoneNames'])
    new = {}

    def add_bone(name):
        """先补齐父骨，再接入身体共用骨或衣物专用骨
        Add ancestors before each shared or garment-specific bone"""
        target = alias.get(name, name)
        if target in new:
            return target
        if target in avatar:
            parent, flags, matrix = avatar[target]
            if parent:
                add_bone(parent)
        else:
            old_parent, flags, matrix = old[name]
            parent = add_bone(old_parent) if old_parent else None
            if parent in avatar:
                matrix = np.linalg.solve(avatar_world[parent], old_world[name])
        new[target] = (parent, flags, matrix)
        return target

    for name in old:
        add_bone(name)

    # 节点显隐命令先遍历衣物层级，只补齐实际涉及的素体子树
    # Complete the body subtrees visited by this garment's visibility commands
    for name in avatar:
        ancestor = name
        while ancestor:
            if any(text in ancestor or text == '_ALL_' for text in masks):
                add_bone(name)
                break
            ancestor = avatar[ancestor][0]

    node_index = {name: index for index, name in enumerate(new)}
    nodes = []
    roots = []
    scale_bones = []
    for name, (parent, flags, matrix) in new.items():
        pos, rot, scale = decompose(matrix)
        index = node_index[name]
        if parent:
            nodes[node_index[parent]].setdefault('children', []).append(index)
        else:
            roots.append(index)
        if flags:
            scale_bones.append(name)
        nodes.append(dict(name=name, translation=[-pos['x'], pos['y'], pos['z']],
                          rotation=[rot['x'], -rot['y'], -rot['z'], rot['w']],
                          scale=components(scale, 'xyz')))

    new_world = world_matrices(new)
    binds = []
    bind_names = []
    for name, old_bind in zip(source['BoneNames'], source['BindPoses'], strict=True):
        # 原绑定矩阵按 Unity 下标顺序存放，按列展开后求解新骨骼的逆绑定矩阵
        target = alias.get(name, name)
        expected = old_world[name] @ np.asarray(old_bind).reshape((4, 4), order='F')
        bind = np.linalg.solve(new_world[target], expected).astype('float32')
        np.testing.assert_allclose(new_world[target] @ bind, expected, atol=2e-6)
        binds.append(bind.ravel().tolist())
        bind_names.append(target)
    if len(set(bind_names)) != len(bind_names):
        raise ValueError('骨骼映射出现重名，请核对原件')

    renderer = source['RootBoneName']
    if renderer in avatar or renderer not in node_index:
        raise ValueError(f'渲染节点 {renderer} 缺失或与素体共用骨重名')
    nodes[node_index[renderer]].update(mesh=0, skin=0)
    mesh, skin, buffer, views, accessors = build_gltf_mesh(source, binds, bind_names, node_index)
    write_json(path, dict(
        asset={'version': '2.0'}, scene=0, scenes=[{'nodes': roots}], nodes=nodes,
        meshes=[mesh], skins=[skin], materials=[{'name': name} for name in materials],
        buffers=[buffer], bufferViews=views, accessors=accessors,
        extras={'kcesModel': {'version': 1001, 'sclBones': scale_bones}},
    ))
    return {bone: alias[bone] for bone in source['BoneNames'] if bone in alias}


def build_gltf_mesh(source, binds, bind_names, node_index):
    """构造含蒙皮、形态键和材质槽的 glTF 网格
    Build a glTF mesh with skin, morph targets and material slots"""
    # 让所有子网格引用同一套顶点，形态键沿用原始顶点编号
    binary = bytearray()
    views = []
    accessors = []

    def add(data, kind, *, integer=False, bounds=False):
        """追加一组对齐的缓冲区数据并返回访问器索引
        Append aligned buffer data and return its accessor index"""
        array = np.asarray(data, dtype='<u2' if integer else '<f4')
        binary.extend(bytes(-len(binary) % 4))
        view = dict(buffer=0, byteOffset=len(binary), byteLength=array.nbytes)
        binary.extend(array.tobytes())
        views.append(view)
        descriptor = dict(bufferView=len(views)-1, componentType=5123 if integer else 5126,
                          count=len(array), type=kind)
        if bounds:
            descriptor.update(min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist())
        accessors.append(descriptor)
        return len(accessors)-1

    # Unity 与 glTF 的 X 轴、纹理 V 方向和三角形绕序不同
    vertices = source['Vertices']
    mirror = np.array([-1, 1, 1])
    positions = np.array([components(v['Position'], 'XYZ') for v in vertices]) * mirror
    normals = np.array([components(v['Normal'], 'XYZ') for v in vertices]) * mirror
    uv = [[v['UV']['X'], 1 - v['UV']['Y']] for v in vertices]
    joints = [[v[f'BoneIndex{i}'] for i in range(4)] for v in source['BoneWeights']]
    weights = [[v[f'Weight{i}'] for i in range(4)] for v in source['BoneWeights']]
    attributes = dict(POSITION=add(positions, 'VEC3', bounds=True), NORMAL=add(normals, 'VEC3'),
                      TEXCOORD_0=add(uv, 'VEC2'), JOINTS_0=add(joints, 'VEC4', integer=True),
                      WEIGHTS_0=add(weights, 'VEC4'))

    if source.get('Tangents'):
        values = [components(t, 'XYZW') for t in source['Tangents']]
        attributes['TANGENT'] = add(np.asarray(values) * [-1, 1, 1, -1], 'VEC4')

    targets = []
    names = []
    for morph in source.get('MorphData') or []:
        target = {}
        for key, field in [('POSITION', 'Vertex'), ('NORMAL', 'Normals')]:
            deltas = np.zeros_like(positions)
            if morph['Indices']:
                values = [components(v, 'XYZ') for v in morph[field]]
                deltas[morph['Indices']] = np.asarray(values) * mirror
            target[key] = add(deltas, 'VEC3', bounds=(key == 'POSITION'))
        targets.append(target)
        names.append(morph['Name'])

    primitives = []
    for index, submesh in enumerate(source['SubMeshes']):
        triangles = np.asarray(submesh).reshape(-1, 3)[:, [0, 2, 1]]
        accessor = add(triangles.ravel(), 'SCALAR', integer=True)
        primitive = dict(attributes=attributes, indices=accessor, material=index)
        if targets:
            primitive['targets'] = targets
        primitives.append(primitive)
    mesh = dict(primitives=primitives)
    if names:
        mesh['extras'] = {'targetNames': names}
    reflect = np.diag([-1, 1, 1, 1])
    matrices = reflect @ np.asarray(binds).reshape(-1, 4, 4) @ reflect
    skin = dict(joints=[node_index[name] for name in bind_names],
                inverseBindMatrices=add(matrices.transpose(0, 2, 1), 'MAT4'))
    encoded = base64.b64encode(binary).decode('ascii')
    buffer = dict(byteLength=len(binary), uri='data:application/octet-stream;base64,' + encoded)
    return mesh, skin, buffer, views, accessors


def references(menu):
    """取出翻裙和半脱等差分菜单的引用
    Collect variation menu references such as lifted and half-off states"""
    for cmd in menu['Commands']:
        name = cmd['Command']
        if name in ('リソース参照', '半脱ぎ'):
            yield asset_key(cmd['Args'][1 if name == 'リソース参照' else 0], '.menu')


def select_menus(src, patterns):
    """从主菜单递归选取差分，允许不同状态共用一个模型
    Follow variation references from selected roots, allowing shared models"""
    available = sorted({name.removesuffix('.json') for name in src.index
                        if name.endswith(('.menu', '.menu.json'))})
    requested = set()
    for pattern in patterns:
        matches = {key for key in available if fnmatchcase(key, pattern.lower())}
        if not matches:
            raise ValueError(f'找不到指定的菜单 {pattern}')
        requested.update(matches)
    selected = {}
    variations = set()

    def visit(key, parent=None):
        """按菜单引用继续查找，已处理的条目不重复加入
        Resolve referenced menus once per asset"""
        if parent:
            variations.add(key)
        if key in selected:
            return
        try:
            entry = src.decode(key)
            category = entry['Category'].lower()
            if category not in CATEGORIES:
                if parent or key in exact:
                    raise ValueError(f'此脚本只转换 wear、skirt 和 onepiece，当前类别为 {category}')
                return
            if entry.get('Signature') != 'CM3D2_MENU':
                raise ValueError('需要 COM3D2 格式菜单')
            if not any(c['Command'].lower() == 'additem' for c in entry['Commands']):
                if parent or key in exact:
                    raise ValueError('缺少 additem，无法确定关联模型')
                return
            selected[key] = entry
            for child in references(entry):
                visit(child, key)
        except (KeyError, IndexError, ValueError) as exc:
            raise ValueError(f'{key} → {exc}') from exc

    exact = {pattern.lower() for pattern in patterns}
    for key in sorted(requested) if patterns else available:
        visit(key)
    if not selected:
        raise ValueError('找不到可移植的上衣、裙子或连衣裙主菜单')
    for key in list(selected):
        if key not in variations and re.search(r'_(mekure|hadake|zurashi)(_|[.])', key):
            if key in exact:
                raise ValueError(f'{key} 是差分，请选择引用它的主菜单')
            src.notes.add(f'{key} 没有主菜单引用，已跳过')
            del selected[key]
    if not set(selected).difference(variations):
        raise ValueError('只找到了差分，请选择引用这些差分的主菜单')
    return selected, variations


def mask_name(name):
    """将旧显隐规则中的扭转骨组名换成素体组名
    Translate common twist group names in visibility rules"""
    return {'Foretwist': 'ForeTwist', 'Uppertwist': 'UpperTwist',
            'momotwist': 'ThighTwist'}.get(name, name)


class Outfit:
    """按菜单的真实引用建立本次移植的资源集合
    Build one set of assets by following menu references"""

    def __init__(self, src, name, menus, variations):
        """初始化共享模型、材质和纹理表
        Initialize the shared model, material and texture tables"""
        self.src = src
        self.prefix = name + '_'
        self.menus = menus
        self.variations = variations
        self.materials = {}
        self.models = {}
        self.masks = defaultdict(set)
        self.textures = {}
        self.small = set()
        self.names = {}
        self.external = set()

    def rename(self, key):
        """为资源生成带作者前缀的小写名并检测碰撞
        Namespace resource names and detect collisions"""
        stem, ext = key.rsplit('.', 1)
        new = self.prefix + safe_stem(stem) + '.' + ext
        existing = self.names.setdefault(new, key)
        if existing != key:
            raise ValueError(f'改名后冲突 {existing} / {key}')
        return new

    def texture(self, value, small=False):
        """登记本地贴图或复用已确认存在的 KCES 共用纹理
        Register local textures or reuse known KCES base resources"""
        key = asset_key(value, '.tex')
        stem = key[:-4]
        path = self.src.find(key) or self.src.find(stem + '.png')
        if not path and stem in SHARED_TEXTURES:
            self.external.add(key)
            return stem
        if not path and stem.startswith('toon'):
            path = self.src.archive(key, 'texture.arc')
        if not path:
            raise ValueError(f'缺少 {key}，请补齐旧 TEX 或同名 PNG，公共渐变可用 --game-data 指定旧游戏 GameData')
        name = self.rename(key)[:-4]
        self.textures[name] = path
        if small or stem.startswith('toon'):
            self.small.add(name)
        return name

    def material(self, key, embedded=None):
        """转换独立材质，必要时使用模型内嵌材质
        Convert an external material or fall back to an embedded model material"""
        name = self.rename(key)
        if name in self.materials:
            return name
        raw = self.src.decode(key, optional=embedded is not None)
        mat = raw['Material'] if raw else embedded
        if raw is None:
            self.src.notes.add(f'{key} 采用模型内嵌材质')
        pmat_key = key[:-5] + '.pmat'
        pmat = self.src.decode(pmat_key, optional=True)
        if not pmat and mat.get('Name'):
            other = asset_key(mat['Name'], '.pmat')
            if other != pmat_key:
                pmat = self.src.decode(other, optional=True)
        if 'Trans' in mat['ShaderName'] and not pmat:
            self.src.notes.add(f'{key} 透明材质未找到 .pmat，沿用 Shader 默认队列')
        if not mat['ShaderName'].startswith('CM3D2/'):
            self.src.notes.add(f'{key} 请确认 KCES2 存在 Shader 模板 {mat["ShaderName"]}')
        entry = dict(version=1000, fileName=name, shaderName=mat['ShaderName'],
                     textureProps=[], colorProps=[], vectorProps=[], floatProps=[], keywordProps=[],
                     renderQueue=int(pmat['RenderQueue']) if pmat else 0, indexedArrayWidth=10)
        for prop in {p['PropName']: p for p in mat['Properties']}.values():
            field = prop['PropName']
            kind = prop['TypeName']
            if field not in PROPERTY_IDS:
                self.src.notes.add(f'{key} 未映射材质属性 {field}，请手工检查')
                continue
            index = PROPERTY_IDS[field]
            if kind == 'tex':
                data = prop.get('Tex2D')
                if prop['SubTag'] not in ('tex2d', 'null'):
                    raise ValueError(f'{key} 的 {field} 使用特殊纹理 {prop["SubTag"]}')
                file = self.texture(data['Name']) if data and data['Name'] else None
                ox, oy = data['Offset'] if data else (0, 0)
                sx, sy = data['Scale'] if data else (1, 1)
                entry['textureProps'].append(dict(type=index, fileName=file, ox=ox, oy=oy, sx=sx, sy=sy))
            elif kind == 'col':
                entry['colorProps'].append(dict(type=index, **vec(prop['Color'], 'rgba')))
            elif kind == 'vec':
                entry['vectorProps'].append(dict(type=index, **vec(prop['Vector'], 'xyzw')))
            elif kind in ('f', 'range'):
                entry['floatProps'].append(dict(type=index, v=prop['Number']))
            else:
                raise ValueError(f'{key} 未支持的属性类型 {kind} {field}')
        self.materials[name] = entry
        return name

    def model(self, key, slots):
        """解析模型的初始材质顺序，保留菜单的换色覆盖
        Resolve initial model materials while retaining per-menu overrides"""
        data = self.src.decode(key)
        if data.get('Signature') != 'CM3D2_MESH' or not 1000 <= data['Version'] <= 2001:
            raise ValueError(f'{key} 需要 COM3D2 格式的 1000 至 2001 版模型')
        if not data.get('BoneNames') or not data.get('SubMeshes'):
            raise ValueError(f'{key} 缺少蒙皮或子网格')
        if key in self.models:
            _, initial, skirt = self.models[key]
            # 共用模型只要有菜单依赖某槽的初始材质，就必须保留该槽的原材质
            # Restore defaults for any slots used without an override by a shared model
            for i in range(len(initial)):
                if i not in slots:
                    initial[i] = self.default_material(data, key, i)
            return data, initial, skirt
        initial = []
        for i in range(len(data['SubMeshes'])):
            if i in slots:
                # 首次装载就使用已提供的覆盖材质，避免依赖未随配色提供的原色贴图
                # Seed the slot from its override so color-only packs need no base texture
                initial.append(self.material(slots[i]).removesuffix('.mate'))
            else:
                initial.append(self.default_material(data, key, i))
        skirt = any('_yure_skirt_' in bone['Name'] for bone in data['Bones'])
        self.models[key] = data, initial, skirt
        return self.models[key]

    def default_material(self, data, key, index):
        """找出未被菜单覆盖的原始材质
        Resolve a slot that relies on the default model material"""
        if index >= len(data['Materials']):
            raise ValueError(f'{key} 的槽 {index} 缺少材质')
        raw = data['Materials'][index]
        return self.material(asset_key(raw['Name'], '.mate'), raw).removesuffix('.mate')

    def menu(self, key):
        """按原顺序移植命令并重写所引用的资源
        Translate commands in order and rewrite their referenced assets"""
        old = self.menus[key]
        category = old['Category'].lower()
        commands = [(cmd['Command'].lower(), list(cmd['Args'] or [])) for cmd in old['Commands']]
        models = {}
        overrides = defaultdict(dict)
        masks = set()
        for command, args in commands:
            if command == 'additem':
                slot = args[1].lower() if len(args) > 1 else category
                if slot not in CATEGORIES or slot in models:
                    raise ValueError(f'需要手工检查额外装备槽 {slot}')
                models[slot] = asset_key(args[0], '.model')
            elif command == 'マテリアル変更':
                overrides[args[0].lower()][int(args[1])] = asset_key(args[2], '.mate')
            elif command in ('node消去', 'node表示', 'パーツnode消去', 'パーツnode表示'):
                masks.add(mask_name(args[1 if command.startswith('パーツ') else 0]))
        if not overrides.keys() <= models.keys():
            raise ValueError('材质命令修改了本菜单未加载的槽位')
        skirt = False
        for slot, model in models.items():
            _, initial, has_skirt = self.model(model, overrides[slot])
            for i in overrides[slot]:
                if i < 0 or i >= len(initial):
                    raise ValueError(f'{model} 材质槽 {i} 越界，共 {len(initial)} 个槽')
            self.masks[model].update(masks)
            skirt |= has_skirt

        is_diff = key in self.variations
        icon = None
        priority = 1
        translated = [dict(type=26, args=['300'])]
        for command, args in commands:
            if command in ('icon', 'icons') and not is_diff and args and args[0]:
                icon = self.texture(args[0], small=True)
            if command == 'priority':
                priority = int(args[0])
            if command in HEADERS or (command == '属性追加' and args == ['所持数表示しない']):
                continue
            if command in ('消去node', 'node消去', 'node表示') and args == ['none']:
                continue
            if command in ('ifcommand', 'endif', 'else', 'アイテム条件', 'ifdef', 'elseifdef', 'endifdef'):
                raise ValueError(f'条件命令 {command} 需要先手动选择分支')
            if command not in COMMANDS:
                self.src.notes.add(f'{key} 未转换命令 {command} {args}，请对照原菜单')
                continue
            if command == 'additem':
                args[0] = self.rename(asset_key(args[0], '.model'))
            elif command == 'アタッチポイントの設定' and len(args) == 4:
                args.extend(['0', '0', '0'])
            elif command == 'マテリアル変更':
                args[2] = self.material(asset_key(args[2], '.mate'))
            elif command in ('リソース参照', '半脱ぎ', 'アイテム'):
                index = 1 if command == 'リソース参照' else 0
                menu = asset_key(args[index], '.menu')
                if menu in self.menus:
                    args[index] = self.rename(menu)
                elif command == 'アイテム':
                    args[index] = menu
                    self.external.add(menu)
                    if not menu.endswith('_del.menu'):
                        self.src.notes.add(f'{key} 引用了外部菜单 {menu}，请核对游戏中是否存在')
                else:
                    raise ValueError(f'缺少差分 {menu}')
            elif command in ('node消去', 'node表示', 'パーツnode消去', 'パーツnode表示'):
                index = 1 if command.startswith('パーツ') else 0
                args[index] = mask_name(args[index])
            elif command in ('tex', 'テクスチャ変更', 'テクスチャ合成', 'テクスチャセット合成'):
                if args[0] != 'del':
                    index = 3 if command in ('tex', 'テクスチャ変更') else 4
                    args[index] = self.texture(args[index]) + '.tex'
            translated.append(dict(type=COMMANDS[command], args=args))
        if not is_diff and not icon:
            self.src.notes.add(f'{key} 主菜单没有图标命令')
        original = self.src.find(key) or self.src.find(key + '.json')
        return dict(version=1005, fileName=self.rename(key), categoryText=category,
                    itemName=None if is_diff else old['ItemName'], iconFileName=icon,
                    infoText=None if is_diff else old['InfoText'].replace('《改行》', '\n'),
                    priority=priority, isDiff=is_diff, colorSetText='null_mpn',
                    targetBodyType=1, attribute=1, defineTagNames=4, defineFirst=4,
                    partsVer={'item1': '', 'item2': 300}, skirt_phys=2 if skirt else 0,
                    srcFileHashCRC32=zlib.crc32(original.read_bytes()), commandList=translated)


def export_textures(outfit, dest, work, exe):
    """复制和转换本次实际引用的旧 TEX 和 PNG
    Convert only textures referenced by the selected assets"""
    for group, mipmaps in [('cloth', 'full'), ('small', 'none')]:
        folder = work / group
        folder.mkdir()
        for name, src in outfit.textures.items():
            if (name in outfit.small) != (group == 'small'):
                continue
            shutil.copyfile(src, folder / (name + src.suffix.lower()))
        if any(folder.glob('*.tex')):
            run_cli(exe, 'convert2image', folder)
            for original in folder.glob('*.tex'):
                if not original.with_suffix('.png').is_file():
                    raise ValueError(f'未能解出 {original.name}')
                original.unlink()
        if any(folder.glob('*.png')):
            run_cli(exe, 'convert2texture2d', folder, '--mipmap', mipmaps)
        for tex in folder.glob('*.tex'):
            shutil.copyfile(tex, dest / tex.name)
    if {path.stem for path in dest.glob('*.tex')} != outfit.textures.keys():
        raise ValueError('贴图转换结果与菜单及材质的引用不一致')


def build(args, dest, work):
    """生成可编辑中间文件、原生资源和 ABA 包并核对索引
    Build editable files, native assets and the ABA pair, then verify the catalog"""
    exe = args.exe
    src = Sources(args.source, work, exe, args.game_data)
    menus, variations = select_menus(src, args.menu)
    outfit = Outfit(src, args.name, menus, variations)
    entries = []
    for key in sorted(menus, key=lambda name: (name in variations, name)):
        try:
            entries.append(outfit.menu(key))
        except (KeyError, ValueError, IndexError, TypeError) as exc:
            raise ValueError(f'{key} → {exc}') from exc

    body = args.body
    if body.suffix.lower() != '.json':
        target = work / 'body.model'
        shutil.copyfile(body, target)
        run_cli(exe, 'convert2json', target)
        body = work / 'body.model.json'
    reference = load_json(body)
    if not reference.get('transData'):
        raise ValueError('--body 需要 KCES 的素体 .model 或其 JSON')
    avatar = skeleton(reference['transData'], ('name', 'parentNo', 'isSCL', 'pos', 'rot', 'scale'))
    aliases = load_json(args.bone_map) if args.bone_map else {}
    if not isinstance(aliases, dict) or any(value not in avatar for value in aliases.values()):
        raise ValueError('--bone-map 应为旧骨名到参考素体中现有骨名的 JSON 对象')
    original_bones = {b['Name'] for model, _, _ in outfit.models.values() for b in model['Bones']}
    for name in aliases.keys() - original_bones:
        src.notes.add(f'骨骼映射中的 {name} 未出现在已选模型里')

    bundle = 'parts_' + args.name
    native = dest / 'package'
    text = native / 'TextAsset'
    mesh_dir = native / 'Mesh'
    tex_dir = native / 'Texture2D'
    gltf = dest / 'gltf'
    edits = dest / 'edit'
    for folder in (text, mesh_dir, tex_dir, gltf, edits):
        folder.mkdir(parents=True)
    models = {}
    for key, (data, materials, has_skirt) in outfit.models.items():
        name = outfit.rename(key)
        try:
            remap = make_model(data, avatar, materials, outfit.masks[key], aliases,
                               gltf / (name.removesuffix('.model') + '.gltf'))
        except (KeyError, IndexError, ValueError, AssertionError, TypeError, np.linalg.LinAlgError) as exc:
            raise ValueError(f'{key} 骨架或网格转换失败，{exc}') from exc
        models[key] = dict(fileName=name, materials=materials, vertices=len(data['Vertices']),
                           bones=len(data['BoneNames']), skirtPhysics=has_skirt, mappedBones=remap)
        print(f"{key} → {name}，{len(materials)} 个材质槽，裙摆物理 {2 if has_skirt else 0}")

    for kind, rows in [('menuassets', entries), ('materialassets', list(outfit.materials.values()))]:
        filename = bundle + '.' + kind
        write_json(edits / (filename + '.json'), dict(fileName=filename, assetArray=rows))
    converted = work / 'converted'
    run_cli(exe, 'gltf2model', gltf, '-o', converted)
    for info in models.values():
        name = info['fileName']
        mesh = name.removesuffix('.model') + '.mmesh'
        shutil.copyfile(converted / name, text / name)
        shutil.copyfile(converted / mesh, mesh_dir / mesh)
    run_cli(exe, 'convert2mod', edits)
    for kind in ('menuassets', 'materialassets'):
        filename = bundle + '.' + kind
        (edits / filename).replace(text / filename)
    export_textures(outfit, tex_dir, work, exe)
    run_cli(exe, 'packAba', native, '-o', bundle)
    catalog = run_cli(exe, 'inspectKcesCatalog', dest / (bundle + '.ct'))
    indexed = re.findall(r'resourceIndex=\d+\s+name="([^"]+)"', catalog)
    expected = {p.name for p in native.rglob('*') if p.is_file()}
    if len(indexed) != len(expected) or set(indexed) != expected:
        raise ValueError('索引中的资源与打包目录不一致，请检查 MeidoSerialization 版本')
    report = dict(bundle=bundle, menus=len(entries), variations=len(variations),
                  materials=len(outfit.materials), textures=len(outfit.textures),
                  assets=len(indexed), models=models, external=sorted(outfit.external),
                  renamed={old: new for new, old in outfit.names.items()}, notes=sorted(src.notes))
    write_json(dest / 'report.json', report)
    for note in report['notes']:
        print('请复核', note)
    print(f"主菜单 {len(entries)-len(variations)}，差分 {len(variations)}，"
          f"模型 {len(models)}，材质 {len(outfit.materials)}，贴图 {len(outfit.textures)}，索引 {len(indexed)} 项")


def main():
    """按命令行选项移植一批衣服，成功后一次性发布输出目录
    Convert the selected garments and publish the directory only on success"""
    parser = argparse.ArgumentParser(description='COM3D2 女装 → KCES2，自动处理上衣、裙子、连衣裙和关联差分')
    parser.add_argument('source', nargs='+', type=Path, help='一个或多个解出的素材目录，递归查找原件')
    parser.add_argument('--name', required=True, help='包和资源的唯一前缀，例如 90135_iris')
    parser.add_argument('--body', type=Path, default=Path('reference/crc_body001.model'),
                        help='KCES 素体 .model 或 .model.json，默认 reference/crc_body001.model')
    parser.add_argument('--menu', action='append', default=[], help='主菜单文件名或通配符，可重复，默认所有受支持的菜单')
    parser.add_argument('--game-data', type=Path, help='旧游戏 GameData，可从 texture.arc 和 prioritymaterial.arc 补公共资源')
    parser.add_argument('--bone-map', type=Path, help='可选的旧骨名到新骨名 JSON 映射')
    parser.add_argument('--exe', type=Path, help='MeidoSerialization.exe 路径，默认依次查找当前目录、脚本目录和 PATH')
    parser.add_argument('-o', '--output', type=Path, help='新建的输出目录，默认在当前目录生成 parts_<name>')
    args = parser.parse_args()
    args.name = args.name.lower()
    if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,59}', args.name):
        parser.error('--name 请以字母或数字开头，最多 60 个英文字母、数字、下划线或短横线')
    if not args.exe:
        for folder in (Path.cwd(), Path(__file__).resolve().parent):
            candidate = folder / 'MeidoSerialization.exe'
            if candidate.is_file():
                args.exe = candidate
                break
        if not args.exe and shutil.which('MeidoSerialization'):
            args.exe = Path(shutil.which('MeidoSerialization'))
    if not args.exe or not args.exe.is_file():
        parser.error('找不到 MeidoSerialization，请用 --exe 指定')
    args.exe = args.exe.resolve()
    if not args.body.is_file():
        parser.error(f'找不到素体 {args.body}，请用 --body 指定')
    if args.game_data and not args.game_data.is_dir():
        parser.error(f'找不到旧游戏 GameData 目录 {args.game_data}')
    output = (args.output or Path('parts_' + args.name)).resolve()
    if output.exists():
        parser.error(f'输出目录已存在，请换一个 -o 路径以保留已有修改\n{output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = output.parent / ('.kces-build-' + uuid4().hex)
    stage.mkdir()
    try:
        dest = stage / 'result'
        build(args, dest, stage)
        dest.rename(output)
    finally:
        if stage.resolve().parent == output.parent and not stage.is_symlink():
            shutil.rmtree(stage)
    print('完成', output)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError, TypeError, RecursionError) as error:
        sys.exit(f'转换失败，{error}')
