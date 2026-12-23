# 第 4 课　将 COM3D2 上衣和裙子移植到 KCES2

本课由 GPT-6.3 Astra xhigh 编写基础


上一课末尾说要拿衣服来讲怎么借用 KCES 的骨架。这次用《LAMUNATION!》的 `dress118` 做一套能分开选的上衣和裙子。上衣和裙子都已经在 KCES2 里试穿过，穿着正常。

先打开 `dress118_skrt_i_.menu`。

明明只选了一条裙子，怎么还要再找两份菜单？再看 `dress118_wear_i_.menu`，材质怎么按 `1、3、2` 排？沿着这两处引用往下找，就能列全这次需要的文件。



本课按原配色移植，保留透明装饰、身体形态键和裙摆物理。随课的 dress118.py 负责对齐素体骨架、生成 glTF 和两份可编辑的 JSON。

下面会用原件说明每一步改了什么，也可以用 KCES MOD EDITOR 打开生成的文件逐项对照。


如果想直接移植另一套衣服，可用 通用女装移植脚本(./com3d2_to_kces2.py)，用法见文末「八、换一套衣服怎么跑」。本课前七节用 `dress118.py` 分步演示，方便对照每个文件。

脚本在 [素材包](https://github.com/MeidoPromotionAssociation/COM3D2_Simple_MOD_Guide_Chinese/tree/main/%E7%B4%A0%E6%9D%90%E5%8C%85) 文件夹里面，这两个脚本是 GPT-6.3 Astra xhigh 写的，我自己没看过。

## 一、从两个主菜单找齐原件

用 SybarisArcEditor 分别搜索 `dress118_wear` 和 `dress118_skrt`。这套衣服的原件在 CM3D2 的 dlc081 里，手里已有解出的 COM3D2 格式散文件就直接按下表整理。

KCES2 这边用 ABA EXPLORER 解包 `GameData\assets\parts.aba`，取 `TextAsset\crc_body001.model` 做女素体骨架参考。解包操作见[第 1 课](./第1课--KCES的MOD结构和与COM3D2的区别.md)。

| 到哪里找 | 取哪些文件 | 放进练习目录的哪个文件夹 |
|---|---|---|
| `menu_dlc081.arc` | `dress118_wear_i_.menu`、`dress118_skrt_i_.menu`、`dress118_skrt_mekure_i_.menu`、`dress118_skrt_mekure_back_i_.menu` | `source` |
| `model_dlc081.arc` | `dress118_wear.model`、`dress118_skrt.model`、`dress118_skrt_mekure.model`、`dress118_skrt_mekure_back.model` | `source` |
| `material_dlc081.arc` | `dress118_wear_1.mate`、`dress118_wear_2.mate`、`dress118_wear_3.mate`、`dress118_skrt.mate` | `source` |
| `prioritymaterial.arc` | `dress118_wear_2.pmat`、`dress118_wear_3.pmat` | `source` |
| `texture_dlc081.arc` 中的 `dress118` 目录 | `wear_1`、`wear_2`、`wear_3`、`skrt` 各一张主图和一张 `_shadow`，再取 `dress118_wear_i_.tex`、`dress118_skrt_i_.tex` 两个图标 | `png` |
| `texture.arc` 的 `texture\toon` | `toondress_shadow.tex`，四个材质都会用到 | `png` |
| KCES2 的 `parts.aba` | `crc_body001.model`，本课只读里面的骨骼层级和变换 | `reference` |

**先数文件。** 原文件里是 4 份菜单、4 个模型、4 份材质、2 份优先级材质，共 14 个文件。`png` 里先放 11 张旧 TEX。`reference` 里放 1 个 KCES 素体模型。把文件直接放到对应文件夹这一级，保留原文件名。

容易漏的是最后补的 `toondress_shadow.tex`。打开 `dress118_wear_1.mate`，找到 `_ShadowRateToon`，可以看到纹理名 `toonDress_shadow`。按这个名字去基础包找。只搜 `dress118` 会漏掉它。

## 二、从旧文件生成能编辑的 KCES2 资源

### 1. 准备练习目录

在空目录放入 [MeidoSerialization.exe](https://github.com/MeidoPromotionAssociation/MeidoSerialization/releases) 和本课的 dress118.py。

下载脚本时在 GitHub 选 **Download raw file**。安装 Python 3.10 或更新版、NumPy 和 ImageMagick 7。下面的命令都在这个目录的 PowerShell 里运行。已装 NumPy 可以跳过第一行。

~~~powershell
python -m pip install numpy
magick -version
.\MeidoSerialization.exe gltf2model --help
~~~

后两行分别检查贴图工具和模型转换命令。文件夹按下面摆好，`package` 留到最后放成品。

~~~text
dress118练习/
  ├─ MeidoSerialization.exe
  ├─ dress118.py
  ├─ source/       旧菜单、模型、材质和 .pmat
  ├─ png/          旧 TEX，包含两张图标和共用的阴影渐变图
  └─ reference/    crc_body001.model
~~~

### 2. 解出原件，生成四个模型

~~~powershell
.\MeidoSerialization.exe convert2json .\source
.\MeidoSerialization.exe convert2json .\reference\crc_body001.model
py .\dress118.py
.\MeidoSerialization.exe gltf2model .\gltf -o .\converted
~~~

| 运行到哪一步 | 这一步做了什么 | 可以打开什么检查 |
|---|---|---|
| 第一行 | 读取 COM3D2 的二进制文件，在原件旁生成同名 JSON | `source\dress118_wear_i_.menu.json` 的 `Commands`、`dress118_wear.model.json` 的 `Materials` |
| 第二行 | 解出 KCES 素体的骨架 | `reference\crc_body001.model.json` 的 `transData` |
| 第三行 | 用素体对齐共享骨骼，保留衣服专用骨，重算绑定矩阵。同时把旧菜单、材质和两份渲染队列转成 KCES 编辑格式 | `gltf` 内 4 个模型，`edit` 内一份 `.menuassets.json` 和一份 `.materialassets.json` |
| 第四行 | 读取 glTF 里的网格、蒙皮、骨架、形态键和材质名，生成 KCES 的模型描述和原生 Unity 网格 | `converted` 内 4 个 `.model` 和 4 个 `.mmesh` |

`dress118.py` 针对这套原件的文件名、骨架和命令编写。每次运行都会重新生成 `gltf` 和 `edit` 里的同名文件。想手动改材质或菜单，先完成这一步，往后直接改 `edit` 里的 JSON。

想在 Blender 里检查模型，可以直接导入生成的 `.gltf`。选上衣，在材质属性里轮流选中三个槽，进编辑模式，取消全选，再点材质槽下的「选择」，就能看到每个材质实际管哪部分面。glTF 在这里用来传网格、骨架和材质名，游戏里的 Shader 与贴图要到第四节再接。

## 三、衣服怎样跟着新素体动

### 1. 找到身体共用骨和衣物专用骨

把 `source\dress118_wear.model.json` 的 `Bones` 和 `reference\crc_body001.model.json` 的 `transData` 放在一起看。先搜 `Mune_L`。原上衣里它的父节点是 `Bip01 Spine1a`，KCES 素体里中间多了一个 `Spine1aScale`。

~~~text
旧上衣   Bip01 Spine1a → Mune_L → Mune_L_sub
新素体   Bip01 Spine1a → Spine1aScale → Mune_L → Mune_L_sub
~~~

游戏加载模型时，会按名字从素体取同名节点，再写入模型提供的本地位置、旋转和缩放。父节点换了，本地坐标的参照也跟着变。照搬旧坐标就可能让衣服在抬手或调体型时偏位。

本课的脚本按下面的顺序处理。

1. **共用骨跟素体。** 从 `crc_body001.model` 取同名节点的父级、`pos`、`rot`、`scale`、`isSCL`。遇到缺少的中间节点，先把父级补齐。`isSCL` 是游戏创建缩放辅助节点的标志。
2. **上臂扭转骨按位置配对。** 本件上衣左右两侧都将 `Uppertwist_L/R` 对到 `UpperTwist1_L/R`，`Uppertwist1_L/R` 对到 `UpperTwist3_L/R`。这里的 `L/R` 表示左右各做一次。以左侧为例，旧第二根在上臂局部 X 约 `−0.087`，新第 3 根约 `−0.090`，新第 2 根约 `−0.045`。这就是本例选择第 3 根的依据。
3. **衣物专用骨保留原位置。** 从 `Bip01 Pelvis` 往下看，`Skirt` 以及它下面的 12 条链都取自这件衣服。与新父骨相接时，先保留旧节点在整件衣服里的位置和朝向，再换算相对新父骨的本地变换。
4. **重算绑定姿势。** 保留原顶点、UV、子网格和每个顶点的权重。沿着旧 `BoneNames` 的顺序，一个个求出新骨骼对应的逆绑定矩阵，写入 `.mmesh`，同一顺序的骨名写入 `.model` 的 `boneNames`。

举个例子，网格里一个顶点有一部分权重交给第 0 根绑定骨，游戏就取 `boneNames[0]` 和 `BindPoses[0]` 一起计算。普通裙的第 0 根是 `Skirt11_B_yure_skirt_`，前翻裙却是 `Bip01 Pelvis`。直接给前翻裙套用普通裙的绑定表，连第一个索引指的骨头都变了。

自己写转换脚本时，可以用下式检查静止姿势。`W` 是沿父子层级累乘得到的骨骼世界矩阵，`B` 是网格里的逆绑定矩阵。两边的骨名按上面的映射对应。

~~~text
W新 × B新 = W旧 × B旧
B新 = inverse(W新) × W旧 × B旧
~~~

在 `dress118.py` 里搜索 `np.linalg.solve` 就能找到计算位置。脚本读旧 `BindPoses` 时按列还原矩阵，写 glTF 时还要转换坐标系和三角形绕序。用脚本生成后直接交给 `gltf2model`，这几步只做一次。

### 2. 为什么要做四对模型

![从原模型绘出的裙摆骨链与普通裙、前翻裙、后翻裙的网格对照](image/dress118-skirt-rig.png)

上图用原件的顶点和骨骼坐标绘制。三条裙子共用同一套贴图，每条都有自己的网格、蒙皮和形态键差分。打开 `converted` 里的模型时，按下表核对。`modelName` 要能在该模型的 `transData` 中找到，游戏会把蒙皮渲染器挂到这个节点。

| 模型后缀 | `modelName` | 顶点数 | 各子网格三角面数 | `boneNames` 数量 | 形态键数 |
|---|---|---:|---|---:|---:|
| `wear` | `p_wear` | 5,482 | 7,546、96、96 | 54 | 6 |
| `skrt` | `p_skirt` | 1,722 | 1,980 | 52 | 3 |
| `skrt_mekure` | `p_skirt_mekure` | 1,722 | 1,980 | 32 | 3 |
| `skrt_mekure_back` | `p_skirt_mekure_back` | 1,722 | 1,980 | 52 | 3 |

`transData` 记录整个层级，`boneNames` 只列网格绑定表。前翻裙的层级仍有 12 条完整裙摆链，绑定表只用到其中 28 根裙摆骨和 4 根身体骨，看到 32 就对了。

上衣形态键是 `arml`、`hara`、`munel`、`munetare`、`regfat`、`regmeet`。三个裙模各有 `hara`、`regfat`、`regmeet`。例如同一个 `hara`，普通裙影响 564 个顶点，前翻裙影响 784 个顶点，后翻裙影响 565 个顶点。要保留每款自己的 `v_index` 和对应差分。

### 3. 需要手动改网格时

在 Blender 里一次导入一件衣物的 glTF。要对照素体，可另外将 `crc_body001.model` 和配套的 `crc_body001.mmesh` 放在一起，对这份 KCES 的 `.model` 运行 `convert2gltf`，再把得到的 GLB 导入同一场景。检查肩线、腰线、裙摆根部，切换形态键观察衣服随体型的变化。

改好后每个文件只导出一件衣物的网格和它的骨架。上衣保持一个网格、三个材质槽。

保留 UV、法线、蒙皮、形态键和链末端，导出设置里检查 `Shape Key Normals`、`Tangents` 和 `Shape Key Tangents`。

再用 `gltf2model` 生成一对新文件。Blender 重新导出时可能丢掉 `extras.kcesModel`，因此要按**骨名**对照脚本版的 `isSCL`，检查材质名和 `modelName`。节点序号可能重排，按名字核对父子关系更可靠。[模型转换和 Blender 导出说明](https://github.com/MeidoPromotionAssociation/MeidoSerialization/blob/main/docs/cli-document.md)

## 四、转换贴图，接好三个材质槽

### 1. 哪张图画了什么

![上衣与裙子的主图和阴影图，下排放大两条透明装饰的原图与 Alpha](image/dress118-source-textures.png)

图中上排两组都是 1024×1024。下排两组原图都是 **1024×64**，这里截取左端放大。`wear_2` 和 `wear_3` 的主图 Alpha 逐像素相同，RGB 有细微差别。两条窄图各有自己的 UV 和透明材质，保留原比例和 Alpha。编辑后如果珠子间变成一块连续的色带，先看 PNG 的透明通道。

| 材质属性 | 编辑 JSON 的 `type` | 在本例里填什么 | 改了会影响什么 |
|---|---:|---|---|
| `_MainTex` | 0 | 当前材质同名的主贴图 | 布料、褶皱、装饰的日常颜色，透明材质还取其 Alpha |
| `_ToonRamp` | 2 | 主布料和裙子用 `toonpinka1`，两条透明装饰用 `toonyellowa3` | 受光时的色调过渡，直接引用 KCES 本体里的两张图 |
| `_ShadowTex` | 3 | 对应的 `_shadow` | 同一块布料暗部的颜色和细节。改花纹时，阴影图也要对齐同一个 UV 位置 |
| `_ShadowRateToon` | 4 | `dress118_90135_kces2_toon_shadow` | 控制阴影混合过渡。四个材质共用第一节取出的 `toondress_shadow.tex` |
| 菜单的 `iconFileName` | 菜单字段 | `dress118_90135_kces2_wear_i_` 或 `dress118_90135_kces2_skrt_i_` | 衣柜里的两个 80×80 图标 |

### 2. 先改 PNG 的名字，再生成新 TEX

下面的命令读取 `png` 里的旧 TEX，把导出的 PNG 复制到两个新目录。8 张布料和装饰图放 `cloth`，两个图标和一张阴影渐变图放 `small`。先在新目录里改名，再生成 KCES 的 Unity Texture2D，这样对象名也跟着更新。

~~~powershell
.\MeidoSerialization.exe convert2image .\png
New-Item -ItemType Directory -Force -Path .\cloth, .\small | Out-Null
Get-ChildItem -LiteralPath .\png -Filter '*.png' | ForEach-Object {
    $newName = $_.Name -replace '^dress118_', 'dress118_90135_kces2_'
    $folder = '.\cloth'
    if ($_.Name -eq 'toondress_shadow.png') {
        $newName = 'dress118_90135_kces2_toon_shadow.png'
        $folder = '.\small'
    } elseif ($_.Name -like '*_i_.png') {
        $folder = '.\small'
    }
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $folder $newName)
}
.\MeidoSerialization.exe convert2texture2d .\cloth --mipmap full
.\MeidoSerialization.exe convert2texture2d .\small --mipmap none
~~~

本例给衣料和透明装饰生成完整的 mip 链，远看时可以取较小的图。图标和阴影渐变图只保留原始一级。`convert2texture2d` 会把新 TEX 写在 PNG 旁。若要改图，在 `cloth` 或 `small` 改好 PNG，重跑对应的最后一行就行。`convert2tex` 写出的是 COM3D2 旧格式。

### 3. 对照旧材质和渲染队列

打开 `edit\parts_dress118_90135_kces2.materialassets.json`。`assetArray` 里有四个条目。先看上衣模型 `materialFileName` 的顺序，再按下面的槽号去找材质。容器里的条目可按文件名查找，表中的**槽号从 0 开始**。

| 槽位和序号 | `materialFileName` 的结尾 | `shaderName` | `renderQueue` |
|---|---|---|---:|
| `wear 0` | `wear_1` | `CM3D2/Toony_Lighted_Outline` | 0，沿用模板 |
| `wear 1` | `wear_3` | `CM3D2/Toony_Lighted_Trans` | 3171 |
| `wear 2` | `wear_2` | `CM3D2/Toony_Lighted_Trans` | 3172 |
| `skirt 0` | `skrt` | `CM3D2/Toony_Lighted_Outline` | 0，沿用模板 |

**槽号决定哪一组面用哪份材质，渲染队列决定它在哪个阶段绘制。** 两条透明装饰各有 96 个三角面。旧菜单把 `wear_3` 分给槽 1，`wear_2` 分给槽 2。再打开旧 `.pmat.json`，可以看到 `wear_3` 的队列为 3171，`wear_2` 为 3172。把这两个值分别写回对应材质，绘制时 3171 在前。

例如上衣槽 1，从模型一路跟到贴图，文件名要这样写。

~~~text
.model 的 materialFileName[1]     dress118_90135_kces2_wear_3
.materialassets 条目 fileName     dress118_90135_kces2_wear_3.mate
textureProps 中 type 0 的 fileName  dress118_90135_kces2_wear_3
Texture2D 文件                    dress118_90135_kces2_wear_3.tex
~~~

旧 `.mate` 里每个 `tex` 的 `Offset`、`Scale` 分别拆成 `ox/oy`、`sx/sy`，这里是 `0,0` 和 `1,1`。以下是槽 1 材质条目中与贴图和透明绘制有关的字段节选。完整条目还有颜色和数值参数。

~~~json
{
  "version": 1000,
  "fileName": "dress118_90135_kces2_wear_3.mate",
  "shaderName": "CM3D2/Toony_Lighted_Trans",
  "textureProps": [
    {"type": 0, "fileName": "dress118_90135_kces2_wear_3",        "ox": 0, "oy": 0, "sx": 1, "sy": 1},
    {"type": 2, "fileName": "toonyellowa3",                       "ox": 0, "oy": 0, "sx": 1, "sy": 1},
    {"type": 3, "fileName": "dress118_90135_kces2_wear_3_shadow", "ox": 0, "oy": 0, "sx": 1, "sy": 1},
    {"type": 4, "fileName": "dress118_90135_kces2_toon_shadow",   "ox": 0, "oy": 0, "sx": 1, "sy": 1}
  ],
  "keywordProps": [],
  "renderQueue": 3171,
  "indexedArrayWidth": 10
}
~~~

`indexedArrayWidth = 10` 让材质保存 KCES2 新增的关键字和渲染队列。脚本已经把 `.pmat` 的数值写到这里。手动改完再解回 JSON，检查 `renderQueue` 是否还在。

`colorProps` 的 100、101、102、106 分别对应基础色、阴影色、边缘光色和描边色。`floatProps` 里的 202 是描边宽度，主布料和裙子沿用 `0.0016`。两条透明材质用 203 对应 `_Cutoff`，这里保留 `0`。如果改的是衣服上某一块花纹，直接改那块 UV 对应的主图和阴影图。需要独立颜色滑块时，再按自己的 UV 画 ID 图，用 `partcolordef` 和 `partcolorrgb` 定义并绑定色区。[KCES menu 命令文档](<../../../附录/KCES menu 命令文档.md>)

## 五、把菜单命令逐条接回去

打开 `edit\parts_dress118_90135_kces2.menuassets.json`。本课共有 **两个可选条目和两个差分条目**。需要对照官方写法时，可以在 `parts_bv001.menuassets` 搜索 `crc2_dress117_wear_i_.menu` 和 `crc2_dress117_skrt_i_.menu`。官方这款的材质槽和调色图另有安排，下面的槽号按 `dress118` 原件写。

### 1. 先认清属于整条菜单的字段

| 字段 | 本例用值 | 用途 |
|---|---|---|
| `fileName`、`itemName` | 例如 `dress118_90135_kces2_wear_i_.menu`、`LAMUNATION! · 爱丽丝上衣 [90135]` | 前者供资源引用，后者显示给玩家 |
| `categoryText` | 上衣 `wear`，三种裙子 `skirt` | 决定部件分类。文件名里的 `skrt` 是缩写，装备槽写 `skirt` |
| `version` | `1005` | 菜单序列化版本 |
| `partsVer` | `{"item1":"","item2":300}` | 游戏按 `item2` 判断部件代际，达到 300 就归入 KCES2 |
| `skirt_phys` | 四条都填 `2` | 让具备裙摆骨的模型在 Full 档采用新版裙摆物理 |
| `isDiff` | 上衣、普通裙填 `false`，两个翻裙菜单填 `true` | 差分由主菜单引用 |
| `targetBodyType`、`attribute` | 分别为 `1`、`1` | 女素体、推荐女性使用 |
| `colorSetText`、`defineTagNames`、`defineFirst` | `null_mpn`、`4`、`4` | 沿用部件色标记 `COLOR_BUBUN`。本课显示原贴图配色，新增色区还要提供 ID 图和命令 |

旧菜单开头的 `name`、`setumei`、`icons`、`priority` 分别整理进 `itemName`、`infoText`、`iconFileName`、`priority`。下列 JSON 数组都填入对应条目的 `commandList`。在 KCES MOD EDITOR 里操作时，按同样的顺序添加命令，`args` 里的每个字符串各占一个参数。

### 2. 上衣怎么穿上、遮住身体、保留领口

~~~json
[
  {"type": 26, "args": ["300"]},
  {"type": 27, "args": ["_i_mizugi_del.menu"]},
  {"type": 27, "args": ["_i_onepiece_del.menu"]},
  {"type": 0,  "args": ["dress118_90135_kces2_wear.model", "wear"]},
  {"type": 12, "args": ["chikubi"]},
  {"type": 12, "args": ["bra"]},
  {"type": 12, "args": ["accNipL"]},
  {"type": 12, "args": ["accNipR"]},
  {"type": 12, "args": ["accHeso"]},
  {"type": 37, "args": ["wear", "0", "dress118_90135_kces2_wear_1.mate"]},
  {"type": 37, "args": ["wear", "1", "dress118_90135_kces2_wear_3.mate"]},
  {"type": 37, "args": ["wear", "2", "dress118_90135_kces2_wear_2.mate"]},
  {"type": 13, "args": ["Spine1"]},
  {"type": 14, "args": ["Spine1a"]},
  {"type": 13, "args": ["Mune"]},
  {"type": 13, "args": ["Kata"]}
]
~~~

| 命令 | 参数怎么填 | 穿上时发生什么 |
|---|---|---|
| `26 ver` | `"300"`，放在 `additem` 之前 | 游戏执行到 `additem` 时，把前面读到的版本传给装备槽 |
| `27 アイテム` | 要执行的菜单文件名 | 两行分别调用游戏里的泳装、连衣裙卸下菜单。它们可以在基础包 `parts.menuassets` 中查到 |
| `0 additem` | 模型文件名、装备槽 | 把 `wear.model` 对应的模型装进 `wear` 槽。游戏再由模型找到网格和初始材质 |
| `12 maskitem` | 每行一个被遮挡的槽名 | 上衣可见时遮挡指定槽，如 `bra` 和 `accHeso`。按换装状态控制整件部件的可见性 |
| `37 マテリアル変更` | 装备槽、从 0 开始的材质序号、带 `.mate` 的条目名 | 覆盖对应子网格的材质。槽 1、2 要和第四节的顺序一致 |
| `13 node消去`、`14 node表示` | 匹配骨骼名的字符串 | 对匹配到的节点及其后代记录隐藏或显示规则，最后按同名骨骼处理素体网格 |

**最后四行要连着读。** `Spine1` 能匹配 `Bip01 Spine1`，也能匹配 `Bip01 Spine1a`。先把这一大片藏起来，再用 `Spine1a` 把需要露出的上部恢复，最后分别隐藏 `Mune` 和 `Kata` 两组。把前两行倒过来，后执行的 `Spine1` 就会把刚恢复的范围再盖住。

在 KCES2 1.36.5 里，`TBodySkin.SearchAndAddVisibleFlag` 先遍历这件衣服的层级，用名字包含关系找到起点，沿子节点继续记录。随后 `TBody` 按素体骨名查这些记录。于是，**有些骨即使没分配衣服顶点，也会影响身体遮挡**。这就是脚本给上衣补齐 `Bip01 Spine1` 和肩部相关节点的原因。

检查遮挡时，先让上衣单独显示。领口附近少一片身体，就检查 `Spine1a` 的恢复顺序。肩部仍有身体露出来，先确认上衣 `transData` 里能找到 `Kata_L` 和 `Kata_R`。旧菜单里的 `消去node設定開始` 和 `消去node設定終了` 是原格式的分组标记，本例只转换其中四条实际指令。

### 3. 裙子主菜单怎样找到前翻和后翻

~~~json
[
  {"type": 26, "args": ["300"]},
  {"type": 0,  "args": ["dress118_90135_kces2_skrt.model", "skirt"]},
  {"type": 37, "args": ["skirt", "0", "dress118_90135_kces2_skrt.mate"]},
  {"type": 38, "args": ["めくれスカート", "dress118_90135_kces2_skrt_mekure_i_.menu"]},
  {"type": 38, "args": ["めくれスカート後ろ", "dress118_90135_kces2_skrt_mekure_back_i_.menu"]}
]
~~~

`38 リソース参照` 的第一个参数是游戏识别的状态标签，保留原日文。第二个参数写同一份 `.menuassets` 里要调用的**菜单文件名**。例如前翻时，沿 `めくれスカート` 找到 `dress118_90135_kces2_skrt_mekure_i_.menu`，再执行这条差分自己的命令。

~~~json
[
  {"type": 26, "args": ["300"]},
  {"type": 0,  "args": ["dress118_90135_kces2_skrt_mekure.model", "skirt"]},
  {"type": 37, "args": ["skirt", "0", "dress118_90135_kces2_skrt.mate"]}
]
~~~

后翻差分的 `fileName` 是 `dress118_90135_kces2_skrt_mekure_back_i_.menu`，把上面 `additem` 的第一个参数换成 `dress118_90135_kces2_skrt_mekure_back.model`。两个差分都设 `isDiff = true`，`itemName` 和 `iconFileName` 留空。三种状态使用同一份 `skrt.mate`，改裙子花色只用换一组图片。旧裙子末尾的 `消去node none` 表示这里没有要隐藏的身体节点，新命令列表到这里就结束。

## 六、为什么上衣也填 `skirt_phys = 2`

打开 `wear.model` 和 `skrt.model`，在 `transData` 中搜 `_yure_skirt_`。两件都能搜到 48 个节点，编号从 `01` 到 `12`，每条从 A 排到 D，末尾另有 `nub`。上衣的 `boneNames` 中也有 35 个裙摆骨名，衣摆确实有顶点跟着它们动。

~~~text
Bip01 Pelvis
└─ Skirt
   ├─ Skirt01_A_yure_skirt_
   │  └─ Skirt01_B_yure_skirt_
   │     └─ Skirt01_C_yure_skirt_
   │        └─ Skirt01_D_yure_skirt_
   │           └─ Skirt01_nub
   ├─ Skirt02_A_yure_skirt_
   ├─ ……
   └─ Skirt12_A_yure_skirt_
~~~

以普通裙为例，KCES2 1.36.5 依次做下面几件事。

1. `additem` 读到 `dress118_90135_kces2_skrt.model`。`PartsModelManager.CreateModel` 取模型**内部**的 `fileName`，去掉扩展名，给根对象取名 `_SM_dress118_90135_kces2_skrt`。
2. `DynamicBoneMgr.SetUpGameObject` 找到第一根带 `_yure_skirt_` 的骨骼，取它的父节点 `Skirt`。`DynamicKCES2SkirtBone.InitMagicaCloth2` 遍历这个父节点的直接子节点，把 12 根 A 骨作为链根交给 Magica Cloth 2。保留这个共同父节点和各自的 B、C、D、末端。
3. 本课的模型名没有 `crc2_`，因此用菜单字段 `skirt_phys = 2` 选择新版裙摆物理。**Full** 档按原定物理类型和配置里的碰撞模式运行，**Simple** 档使用 Magica Cloth 2 的 Point 碰撞。单独改 `ver` 无法代替这项设置。
4. 去掉根对象名中的 `_SM_`，先找本模型的 `.dsb2conf`。找不到就读 `default_skirt.dsb2conf`，两者都缺失才使用游戏内置测试参数。本例用游戏自带的默认配置，可以在 `GameData\assets\partsmeta.aba` 里找到。

| 想单独调整的部位 | 给对应模型准备的参数文件 |
|---|---|
| 上衣下摆 | `dress118_90135_kces2_wear.dsb2conf` |
| 普通裙 | `dress118_90135_kces2_skrt.dsb2conf` |
| 前翻裙 | `dress118_90135_kces2_skrt_mekure.dsb2conf` |
| 后翻裙 | `dress118_90135_kces2_skrt_mekure_back.dsb2conf` |

例如只想让普通裙少晃一点，就从 `default_skirt.dsb2conf` 复制一份，按表中普通裙的名字放进 `package\TextAsset`。按第 2 课的方法调阻尼，先只改一个值，回游戏转身、停下，观察裙摆回稳的时间。前翻和后翻使用各自的模型名，所以另两种状态还会继续找各自的配置。

**碰撞在哪里？** 裙摆初始化时，游戏会在脊柱、骨盆、左右大腿、小腿和 `Hip_L/R` 等位置建立碰撞体，并加入地面碰撞。调整链的半径和摩擦可以从 `.dsb2conf` 入手。若只有抬手时肩线被拉长，回第三节看身体骨和蒙皮。若腿抬起时裙摆穿进大腿，先在 Full 档检查裙摆链、权重和实际加载的配置。[第 2 课　Magica Cloth 2](./第2课--在KCES中使用MagicaCloth2让物体有物理效果.md) · [KCES 物理文件格式速查](<../../../附录/KCES 物理文件格式速查.md>)

## 七、打包、回读和试穿

### 1. 生成两个容器，集中收齐 21 个资源

先执行 `convert2mod` 将 `edit` 下的两份 JSON 写回游戏使用的二进制容器。`package` 用空目录起步。接着按类型复制，保留工作目录里的 PNG、JSON 和 glTF，便于以后再改。

~~~powershell
.\MeidoSerialization.exe convert2mod .\edit
New-Item -ItemType Directory -Force -Path .\package\TextAsset, .\package\Mesh, .\package\Texture2D | Out-Null
Copy-Item -Path .\edit\*.menuassets, .\edit\*.materialassets -Destination .\package\TextAsset
Copy-Item -Path .\converted\*.model -Destination .\package\TextAsset
Copy-Item -Path .\converted\*.mmesh -Destination .\package\Mesh
Copy-Item -Path .\cloth\*.tex, .\small\*.tex -Destination .\package\Texture2D
~~~

此时可以用 KCES MOD EDITOR 打开 `package\TextAsset` 里的模型、菜单和材质。若直接在编辑器里修改这个目录，保存后就从这里打包。再次从 `edit` 复制容器会覆盖刚才的修改。

~~~text
package/
├─ TextAsset/    6 个文件
│  ├─ parts_dress118_90135_kces2.menuassets       4 条菜单
│  ├─ parts_dress118_90135_kces2.materialassets   4 份材质
│  ├─ dress118_90135_kces2_wear.model
│  ├─ dress118_90135_kces2_skrt.model
│  ├─ dress118_90135_kces2_skrt_mekure.model
│  └─ dress118_90135_kces2_skrt_mekure_back.model
├─ Mesh/         4 个同名 .mmesh
└─ Texture2D/   11 张 .tex，含 4 张主图、4 张阴影图、2 个图标和 1 张阴影渐变图
~~~

### 2. 用 ABA EXPLORER 或命令行打包

用 ABA EXPLORER 选择 `package` 作为打包目录，输出名填 `parts_dress118_90135_kces2`。命令行等价操作如下。`-o` 后面只写包的基础名，工具会把两个文件放在 `package` 的上一级。

~~~powershell
.\MeidoSerialization.exe packAba .\package -o parts_dress118_90135_kces2
.\MeidoSerialization.exe inspectKcesCatalog .\parts_dress118_90135_kces2.ct
.\MeidoSerialization.exe unpackAba .\parts_dress118_90135_kces2.aba -o .\check
.\MeidoSerialization.exe convert2json .\check\TextAsset
~~~

第二行检查 `.ct` 的索引。按本课默认配置，`Items (21)` 就对了。后两行把成品解到 `check` 并转回 JSON。检查 `wear.model` 的三个材质名、`wear_3` 和 `wear_2` 的队列，再顺着普通裙的两条 `38` 命令找到两个差分和各自的模型。

### 3. 进游戏检查

把 `parts_dress118_90135_kces2.aba` 和 `parts_dress118_90135_kces2.ct` 一起放到 KCES2 的 `GameData\assets` 或 `GameData\dlc` 这一层，重启游戏。在上衣和裙子分类分别找带 `[90135]` 的 `LAMUNATION! · 爱丽丝上衣`、`LAMUNATION! · 爱丽丝裙子`。已有同名试穿包时，先把旧的一对移出扫描目录，避免同名资源重复。

| 试穿动作 | 看到异常时先查哪里 |
|---|---|
| 只穿上衣，转身、抬手，再调体型 | 肩部拉扯查 `UpperTwist`、绑定姿势与权重。领口缺一块查第 5 节四条节点命令的顺序 |
| 拉近看两条透明装饰 | 珠子之间有色块查 Alpha。前后层遮挡异常查 `wear_3 → 3171`、`wear_2 → 3172` 和槽号 |
| 只穿裙子，依次切换普通、前翻、后翻，再恢复 | 只有某个状态缺失时，从 `38` 的标签和菜单名一路查到差分 `additem`、`meshFileName` |
| 上衣和裙子一起穿，转身急停、抬腿、坐下 | 分开检查衣摆和裙摆的链根、`skirt_phys` 及各自模型名对应的 `.dsb2conf` |

换一套衣服练习时，第一步仍然是打开它的主菜单，列出 `additem`、`マテリアル変更` 和 `リソース参照` 指向的文件。材质槽、身体遮挡范围和扭转骨的对应关系都要回到那件衣服的模型上确认。

## 八、换一套衣服怎么跑

[com3d2_to_kces2.py](./com3d2_to_kces2.py) 把上面几步串在一起。下载这一份脚本，准备第二节列出的 Python、NumPy、ImageMagick 7 和 MeidoSerialization.exe，就能从解出的旧文件生成 `.aba` 和 `.ct`。脚本可单独运行。

### 1. 把原件放在同一棵目录下

脚本按 `.menu` 里的 `category` 找上衣 `wear`、裙子 `skirt` 和连衣裙 `onepiece`，支持 COM3D2 的 1000 至 2001 版模型。菜单、材质、模型和贴图可以分开放在子文件夹里。`--menu` 按文件名筛选，指定主菜单后会沿 `リソース参照` 和 `半脱ぎ` 继续找差分。原目录同时有二进制和编辑文件时优先读原件，只有 `.menu.json`、`.model.json`、`.mate.json`、`.pmat.json` 或同名 PNG 时也能读。

沿用本课的练习目录，在它的 PowerShell 里运行下面这行。`source` 和 `png` 是两个输入目录，`--body` 取 KCES2 女素体。通用版会自己解码旧文件和转换贴图。

~~~powershell
py .\com3d2_to_kces2.py .\source .\png --body .\reference\crc_body001.model --name 90135_iris
~~~

如果已经把整套解出的原件放在 `D:\衣服素材`，只想取其中的上衣和裙子，可以这样写。示例路径换成自己的。`--game-data` 指向旧游戏的 `GameData`，脚本可以从 `texture.arc` 和 `prioritymaterial.arc` 补找共用的 Toon 贴图与优先级材质。衣服自己的菜单、模型、材质和贴图仍从输入目录取。

~~~powershell
py .\com3d2_to_kces2.py 'D:\衣服素材' --menu 'dress118_wear_i_.menu' --menu 'dress118_skrt_i_.menu' --body .\reference\crc_body001.model --game-data 'D:\CM3D2\GameData' --name 90135_iris -o .\iris_try2
~~~

`--name` 使用自己的唯一标识，支持英文字母、数字、下划线和短横线。上例里的上衣变成 `90135_iris_dress118_wear.model`，包名为 `parts_90135_iris`。同一件作品修改后重跑可以保留 `--name`，另选一个新 `-o` 目录存放结果。两个版本要同时装进游戏时，给它们使用不同的 `--name`。如果工具放在其他目录，用 `--exe 'D:\Tools\MeidoSerialization.exe'` 指明路径。

### 2. 核对结果

| 输出 | 打开看什么 |
|---|---|
| `parts_90135_iris.aba`、`parts_90135_iris.ct` | 按第七节一起放入游戏目录。通用版保留原菜单的显示名 |
| `report.json` | `renamed` 查旧名和新名，`external` 查借用的游戏资源，`notes` 列出需要复核的命令或属性 |
| `gltf` | 在 Blender 里检查模型、权重和形态键 |
| `edit` | 查看菜单和材质 JSON。手改后用 `convert2mod` 重新编码，并将两个容器复制到 `package\TextAsset` 后再打包 |
| `package` | 已经分好类的成品资源，可以直接用 KCES MOD EDITOR 修改，再用 ABA EXPLORER 或 `packAba` 打包 |

不同衣服不能照套 `dress118` 的数量。比如 `dress117` 的上衣只有一个材质槽，裙子有两个。`dress133` 是连衣裙。`dress139` 的前翻和后翻菜单指向同一个模型，两个状态会复用一份网格。脚本保留每个配色菜单自己的材质命令，只有找到 `_yure_skirt_` 的模型才启用 `skirt_phys = 2`。

### 3. 自动匹配偏了怎么办

脚本按同侧、同类扭转骨在肢体局部 X 轴上的位置找近邻，使用第三节的公式重算绑定姿势。`report.json` 中每个模型的 `mappedBones` 会列出实际参与蒙皮的改名结果。这是初始匹配，换一款衣服仍要在游戏里转肩、抬臂和坐下检查。

比如要手工指定两侧上臂第二根旧扭转骨的去向，把下列内容存成 UTF-8 的 `bones.json`，运行时加上 `--bone-map .\bones.json`。左边写旧模型里的骨名，右边写参考素体 `transData` 中已有的骨名。

~~~json
{
  "Uppertwist1_L": "UpperTwist3_L",
  "Uppertwist1_R": "UpperTwist3_R"
}
~~~

遇到缺失的差分、模型、指定材质、贴图或内容不同的同名文件，脚本会指出文件名并停止。先补齐资源或缩小输入目录再运行。特殊条件分支需要先在原菜单中选好要保留的分支。没有对应关系的命令和材质属性会记在 `notes` 里，按原件逐项复核。模型的贴合、局部重刷权重、专属碰撞参数与新调色分区仍需要按衣服处理。
