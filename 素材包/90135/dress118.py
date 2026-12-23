"""第 4 课 · dress118 的上衣和三种裙子，输入为 MeidoSerialization 导出的 JSON

把脚本放在练习目录，原始 JSON 放入 source，crc_body001.model.json 放入 reference
运行后得到 gltf 目录下的可转换模型、edit 目录下的菜单和材质 JSON
"""
import base64
import json
from pathlib import Path
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parent
PREFIX = 'dress118_90135_kces2'
BUNDLE = 'parts_' + PREFIX
PARTS = ('wear', 'skrt', 'skrt_mekure', 'skrt_mekure_back')


def read(filename):
    """读取 MeidoSerialization 导出的原件 JSON
    Read source JSON exported by MeidoSerialization"""
    path = ROOT / 'source' / filename
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(filename, data):
    """将生成的模型或编辑用 JSON 存入练习目录
    Write a model or an editable JSON container to the exercise folder"""
    target = ROOT / ('gltf' if filename.endswith('.gltf') else 'edit') / filename
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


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
        parent_name = rows[row[parent]][name] if row[parent] >= 0 else None
        matrix = transform(components(row[pos], axes), components(row[rot], quat_axes),
                           components(row[scale], axes) if row.get(scale) else [1, 1, 1])
        nodes[row[name]] = (parent_name, row[flags], matrix)
    return nodes


def world_matrices(nodes):
    """从父骨到子骨累乘，得到同一坐标系中的骨骼变换
    Accumulate transforms down the hierarchy into a common coordinate space"""
    out = {}

    def get(name):
        """取得节点的世界矩阵并缓存结果
        Compute and cache the world matrix of a node"""
        if name not in out:
            parent, _, local = nodes[name]
            out[name] = get(parent) @ local if parent else local
        return out[name]

    return {name: get(name) for name in nodes}


def new_name(old_name):
    """替换本课原件的文件名前缀
    Replace the filename prefix of a lesson asset"""
    return PREFIX + old_name.lower().removeprefix('dress118')


def make_model(part, avatar):
    """以素体共用骨为基准移植衣物，并重算逆绑定矩阵
    Retarget the garment to shared body bones and update inverse bind matrices"""
    source = read(f'dress118_{part}.model.json')
    if source.get('Signature') != 'CM3D2_MESH' or source['Version'] != 1000:
        raise ValueError(f'{part} 需要本课使用的原始 1000 版模型')
    old = skeleton(source['Bones'], ('Name', 'ParentIndex', 'HasScale', 'Position', 'Rotation', 'Scale'))
    old_world = world_matrices(old)
    avatar_world = world_matrices(avatar)
    # 这里的原件只有上臂扭转骨参与蒙皮，其他别名只对齐层级
    alias = {
        f'{old_base}_{side}': f'{new_base}_{side}'
        for side in ('L', 'R')
        for old_base, new_base in (
            ('momotwist', 'ThighTwist1'), ('momotwist2', 'ThighTwist3'),
            ('Uppertwist', 'UpperTwist1'), ('Uppertwist1', 'UpperTwist3'),
        )
    }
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

    # 上衣的 node 命令遍历衣物层级，补齐相应的素体子树以匹配身体骨名
    mask_roots = ('Bip01 Spine1', 'Kata_L', 'Kata_R') if part == 'wear' else ()
    if mask_roots:
        for name in avatar:
            ancestor = name
            while ancestor and ancestor not in mask_roots:
                ancestor = avatar[ancestor][0]
            if ancestor:
                add_bone(name)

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
    nodes[node_index[renderer]].update(mesh=0, skin=0)
    materials = [new_name(mat['Name']) for mat in source['Materials']]
    mesh, skin, buffer, views, accessors = build_gltf_mesh(source, binds, bind_names, node_index)
    write(f'{PREFIX}_{part}.gltf', dict(
        asset={'version': '2.0'}, scene=0, scenes=[{'nodes': roots}], nodes=nodes,
        meshes=[mesh], skins=[skin], materials=[{'name': name} for name in materials],
        buffers=[buffer], bufferViews=views, accessors=accessors,
        extras={'kcesModel': {'version': 1001, 'sclBones': scale_bones}},
    ))
    print(f"{part}  顶点 {source['VertCount']}  材质槽 {len(materials)}  绑定骨 {len(binds)}")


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

    targets = []
    names = []
    for morph in source['MorphData']:
        target = {}
        for key, field in [('POSITION', 'Vertex'), ('NORMAL', 'Normals')]:
            deltas = np.zeros_like(positions)
            deltas[morph['Indices']] = np.array([components(v, 'XYZ') for v in morph[field]]) * mirror
            target[key] = add(deltas, 'VEC3', bounds=(key == 'POSITION'))
        targets.append(target)
        names.append(morph['Name'])

    primitives = []
    for index, submesh in enumerate(source['SubMeshes']):
        triangles = np.asarray(submesh).reshape(-1, 3)[:, [0, 2, 1]]
        accessor = add(triangles.ravel(), 'SCALAR', integer=True)
        primitives.append(dict(attributes=attributes, indices=accessor, material=index, targets=targets))
    mesh = dict(primitives=primitives, extras={'targetNames': names})
    reflect = np.diag([-1, 1, 1, 1])
    matrices = reflect @ np.asarray(binds).reshape(-1, 4, 4) @ reflect
    skin = dict(joints=[node_index[name] for name in bind_names],
                inverseBindMatrices=add(matrices.transpose(0, 2, 1), 'MAT4'))
    encoded = base64.b64encode(binary).decode('ascii')
    buffer = dict(byteLength=len(binary), uri='data:application/octet-stream;base64,' + encoded)
    return mesh, skin, buffer, views, accessors


def make_menus():
    """将本款衣服和裙子的菜单命令转换成 KCES 条目
    Convert this outfit’s menu commands into KCES entries"""
    translations = {'additem': 0, 'maskitem': 12, 'node消去': 13, 'node表示': 14,
                    'アイテム': 27, 'マテリアル変更': 37, 'リソース参照': 38}
    titles = {'wear': '爱丽丝上衣', 'skrt': '爱丽丝裙子'}
    entries = []
    for part in PARTS:
        source_path = ROOT / 'source' / f'dress118_{part}_i_.menu'
        source = read(source_path.name + '.json')
        commands = [dict(type=26, args=['300'])]
        for command in source['Commands']:
            key = command['Command']
            if key not in translations:
                continue
            args = [new_name(a) if a.lower().startswith('dress118') else a for a in command['Args']]
            if key == 'アイテム':
                args = [arg.lower() for arg in args]
            commands.append(dict(type=translations[key], args=args))
        difference = part not in titles
        base = f'{PREFIX}_{part}_i_'
        entries.append(dict(version=1005, fileName=base+'.menu',
                            itemName=None if difference else f'LAMUNATION! · {titles[part]} [90135]',
                            iconFileName=None if difference else base,
                            infoText=None if difference else source['InfoText'].replace('《改行》', '\n'),
                            priority=1, isDiff=difference, categoryText=source['Category'],
                            colorSetText='null_mpn', defineTagNames=4, defineFirst=4,
                            targetBodyType=1, attribute=1, partsVer={'item1': '', 'item2': 300},
                            srcFileHashCRC32=zlib.crc32(source_path.read_bytes()),
                            skirt_phys=2, commandList=commands))
    write(BUNDLE+'.menuassets.json', dict(fileName=BUNDLE+'.menuassets', assetArray=entries))


def make_materials():
    """转换材质属性并把透明材质的队列写入新布局
    Convert material properties and store transparent render queues in the new layout"""
    texture_types = {'_MainTex': 0, '_ToonRamp': 2, '_ShadowTex': 3, '_ShadowRateToon': 4}
    color_types = {'_Color': 100, '_ShadowColor': 101, '_RimColor': 102, '_OutlineColor': 106}
    float_types = {'_Shininess': 200, '_OutlineWidth': 202, '_Cutoff': 203, '_RimPower': 205, '_RimShift': 206}
    entries = []
    for part in ('wear_1', 'wear_2', 'wear_3', 'skrt'):
        source = read(f'dress118_{part}.mate.json')['Material']
        queue = 0
        if part in ('wear_2', 'wear_3'):
            queue = read(f'dress118_{part}.pmat.json')['RenderQueue']
        entry = dict(version=1000, fileName=f'{PREFIX}_{part}.mate', shaderName=source['ShaderName'],
                     textureProps=[], colorProps=[], vectorProps=[], floatProps=[], keywordProps=[],
                     renderQueue=queue, indexedArrayWidth=10)
        for prop in {p['PropName']: p for p in source['Properties']}.values():
            key = prop['PropName']
            if prop['TypeName'] == 'tex':
                data = prop['Tex2D']
                name = data['Name'].lower()
                if name == 'toondress_shadow':
                    name = PREFIX+'_toon_shadow'
                elif name.startswith('dress118_'):
                    name = new_name(name)
                entry['textureProps'].append(dict(type=texture_types[key], fileName=name,
                                                  ox=data['Offset'][0], oy=data['Offset'][1],
                                                  sx=data['Scale'][0], sy=data['Scale'][1]))
            elif prop['TypeName'] == 'col':
                entry['colorProps'].append(dict(type=color_types[key], **vec(prop['Color'], 'rgba')))
            elif prop['TypeName'] == 'f':
                entry['floatProps'].append(dict(type=float_types[key], v=prop['Number']))
            else:
                raise ValueError(prop)
        entries.append(entry)
    write(BUNDLE+'.materialassets.json', dict(fileName=BUNDLE+'.materialassets', assetArray=entries))


def main():
    """生成第 4 课所用的四个模型和两个容器的编辑文件
    Generate the four model files and two editable containers for lesson 4"""
    for folder in ('gltf', 'edit'):
        (ROOT / folder).mkdir(exist_ok=True)
    body_path = ROOT / 'reference' / 'crc_body001.model.json'
    avatar = json.loads(body_path.read_text(encoding='utf-8-sig'))['transData']
    avatar = skeleton(avatar, ('name', 'parentNo', 'isSCL', 'pos', 'rot', 'scale'))
    for part in PARTS:
        make_model(part, avatar)
    make_menus()
    make_materials()
    print("已生成 4 个 glTF、1 份菜单 JSON 和 1 份材质 JSON")


if __name__ == '__main__':
    main()
