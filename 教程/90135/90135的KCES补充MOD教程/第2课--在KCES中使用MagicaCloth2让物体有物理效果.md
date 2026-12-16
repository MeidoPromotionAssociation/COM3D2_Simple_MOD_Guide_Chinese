# 第 2 课，在 KCES 中使用 Magica Cloth 2 让物体有物理效果

COM3D2 第 6 课讲的是 COM3D2 的摇曳骨（Dynamic Bone + `.phy` / `.col`）。

这一课讲 KCES 时代的新东西。

先说明一下这堆名字的关系，不然后面会晕：

- **COM3D2.5** 是 COM3D2 的半代升级版，Unity 从 5.6.4 升到了 2022.3.62，顺便带来了 Magica Cloth 2 插件，并且支持读取 KCES 做的东西。
- **CRC3D3** 是 KISS 的新游戏
- **KCES** 是 KISS 后来推出的专用角色编辑系统，以后的角色编辑和 MOD 都在这里做，做完可以导出到 COM3D2.5 使用。（版本号到 1.34.5）
- **KCES2** 是 KCES1 的小幅升级版（版本号从 1.35.0 开始），兼容 KCES1 的文件，做完可以导出到 COM3D2.5 和 CRC3D3 使用。

（不懂为什么要整一个 KCES2，你说再卖一次吧，CRC3D3 又是直接包含 KCES2 的，它又不单卖）

因此 MOD 只需要做在 KCES2 上，就能在 COM3D2.5 和 CRC3D3 中使用。

<br>

> **本课状态**：这是目前从 KCES2 代码里挖出来的信息整理，KCES 的 MOD 生态还很新，实操细节还在摸索中，后续会继续补充。（也许吧）
> 不涉及 CRC3D3 的代码，不知道导出到 CRC3D3 中参数生效等细节是否还生效
> 格式层面的细节（二进制布局、字段表、命名规则）都放在附录 [KCES 物理文件格式速查](https://github.com/MeidoPromotionAssociation/COM3D2_Simple_MOD_Guide_Chinese/blob/main/%E9%99%84%E5%BD%95/KCES%20%E7%89%A9%E7%90%86%E6%96%87%E4%BB%B6%E6%A0%BC%E5%BC%8F%E9%80%9F%E6%9F%A5.md) 里，本课只讲怎么做。

<br>

## Magica Cloth 2 不是 KCES2 独有的

先纠正一个容易产生的误解：**Magica Cloth 2 在 KCES1 的后期版本里就已经加进来了**，不是 KCES2 才有的东西。

翻代码可以确认：KCES 1.34.5 里 `MagicaClothV2` 程序集、`.db2conf` / `.dsb2conf` / `.dsl2conf` 三个扩展名、`MagicaCloth2*Init` 那一套方法全都在。

KCES1 和 KCES2 的真正区别是**启用范围**：

| | KCES1（1.34.5） | KCES2（1.35.1 / 1.36.0） |
|---|---|---|
| 头发 | 只有 KCES2 型头发（`ver ≥ 300`）或 `crc2_` 才建 Magica Cloth 2 | **无条件建** |
| 裙子 | 只有 `crc2_` 或 `skirt_phys 2` 才建 | **无条件建** |
| 挂件 | **完全不建**，只有一代自研摇曳骨 | **无条件建** |
| 袖子 | 建 | 建 |
| 画质档位切换 | 无 | 有（`Stop` / `Simple` / `Full`） |

所以"给挂件加 Magica Cloth 2 物理"这件事确实是 KCES2 才普遍可用，但文件格式和骨骼命名规则在 KCES1 就定下来了，两边通用。

本课后面凡是写"KCES"的地方指两代通用，写"KCES2"的地方是 KCES2 专有行为。

<br>

## 好消息：你不需要打开 Unity

看到 "Magica Cloth 2 是个 Unity 插件" 的时候，很多人第一反应是"那我是不是要装 Unity、装插件、做 prefab、打 AssetBundle"。

**不需要。**

游戏是在**运行时用代码现场搭出** `MagicaCloth` 组件的。它会：

1. 扫描你模型里的骨骼，找名字符合规则的
2. 复制出一套"虚拟骨骼"
3. 在虚拟骨骼上 `AddComponent<MagicaCloth>()`，设成 BoneCloth 模式
4. 从配置文件里读参数灌进去
5. 每帧把虚拟骨骼算出来的旋转抄回你的真骨骼

所以 MOD 作者要做的还是老两样：**骨骼命名** + **配置文件**。和 COM3D2 一样的，只是文件名和参数格式换了。

<br>

## 一、骨骼命名 —— 依然是一切的基础

游戏靠骨骼名字判断这是什么类型的摇曳骨：

| 名字里包含 | 判定为 | 用的组件 |
|---|---|---|
| `_yure_hair_` | 头发 | `DynamicYureBone` + Magica Cloth 2 |
| `_yure_skirt_` | 裙子 | `DynamicSkirtBone` → `DynamicKCES2SkirtBone` |
| `_yure_sode` | 袖子 | `DynamicSleeveBone`（**只有 Magica Cloth 2，没有旧实现**） |
| `_yure_` | 其他（挂件等） | `DynamicYureBone` + Magica Cloth 2 |

判定是互斥的：名字里有 `_yure_skirt_` 的骨骼不会被"头发"或"其他"抢走。另外名字里含 `Mune` 的骨骼会被明确排除（那是乳摇，走另一套）。

### 骨骼名要同时满足两个条件

这是最容易被忽略的一点。游戏找骨骼是**两步走**：

1. 先用上表的关键词找到**一根**骨骼，用来判断"这个物体上有哪类摇曳骨"
2. 再用另一个模式去**收集实际参与模拟的骨骼**

而第 2 步的筛选函数会**同时要求**"匹配收集模式"和"匹配这一类的关键词"。所以真正可用的名字得两个都含：

| 部位 | 判定关键词 | 收集模式 | 名字必须同时含 | 推荐写法 |
|---|---|---|---|---|
| 头发 | `_yure_hair_` | `_yure_` | `_yure_hair_` | `xxx_A_yure_hair_01` |
| 裙子 | `_yure_skirt_` | 直接子级含 `_yure_skirt_` | `_yure_skirt_` | `Skirt01_A_yure_skirt_h_` |
| **袖子** | `_yure_sode` | `_A_yure_` | **`_A_yure_` 和 `_yure_sode` 都要有** | `xxx_A_yure_sode_01` |
| 挂件等 | `_yure_` | `_A_yure_` / `_yure_hard_\d\da` / `_yure_soft_\d\da` | 收集模式本身就含 `_yure_` | `xxx_A_yure_001` |

**袖子那一行是重点**：光叫 `_yure_sode_01` 是收集不到的（不含 `_A_yure_`），光叫 `_A_yure_01` 也不行（不含 `_yure_sode`，会被当成普通挂件）。写成 `_A_yure_sode` 才两个都满足。

### 搜索范围：只有头发有层级限制

| 部位 | 搜索起点 | 深度 |
|---|---|---|
| 头发 | 判定骨骼的**父节点** | **只扫直接子级** |
| 裙子 | 判定骨骼的**父节点** | 只扫直接子级 |
| 袖子 / 挂件 | **模型根节点** | 深度优先递归，整个骨架都扫 |

所以挂件和袖子的摇曳骨可以挂在骨架任意位置、任意深度，不用讲究；头发和裙子则必须是"一个父骨骼下面的一排兄弟"。

### ⚠ 坑 1：COM3D2 常用的 `_yure_soft_001` 在 KCES 里不认

第 6 课里我们用的是 `_yure_soft_001`、`_yure_soft_a` 这种命名。COM3D2 / COM3D2.5 是用 `Contains("_yure_soft_")` 判断的，所以后面跟什么都行。

**但 KCES 改成了正则**（KCES1 和 KCES2 都是）：

```
_yure_hard_\d\da
_yure_soft_\d\da
```

`\d\da` 意思是"两位数字 + 字母 a"。所以：

| 骨骼名 | COM3D2.5 | KCES / KCES2 |
|---|---|---|
| `_yure_soft_001` | ✅ | ❌ |
| `_yure_soft_a` | ✅ | ❌ |
| `_yure_soft_00a` | ✅ | ✅ |
| `_A_yure_001` | ✅ | ✅ |

**结论：KCES 里做挂件，用 `_A_yure_` 前缀最保险**，官方的裙子和袖子都用这个。想沿用 soft / hard 的话必须写成 `_yure_soft_00a` / `_yure_hard_01a` 这种形式。

顺带一提，这三个模式是**短路**的：只要 `_A_yure_` 先找到了骨骼，后面两个正则就根本不会跑。

### ⚠ 坑 2：头发的根骨骼必须是兄弟

头发走的是 `SearchRootBoneList`，它**只扫判定骨骼父节点的直接子级**。所以每一束头发的根骨骼要挂在同一个父骨骼下面，成为兄弟关系。不能这一束挂在 A 下面、那一束挂在 B 下面。

### ⚠ 坑 3：袖子骨骼数量必须是偶数

`DynamicSleeveBone` 会把找到的骨骼**按数量对半切成两组**，前一半当左袖、后一半当右袖，各建一个 `MagicaCloth`。

关键是"前一半"按的是**深度优先遍历顺序**，不是名字排序。所以要求是：

- 总数必须是偶数
- 左右对称
- 遍历顺序上，一侧的骨骼要全部排在另一侧之前（通常把左袖的骨链都挂在一个父骨骼下、右袖挂在另一个，并让左边那个在层级里靠前，就自然满足）

切错了两只袖子就串了，而且不会报错。

### ⚠ 坑 4：头发部位的挂件，摇曳骨会被上移一级

这条只影响 **MPN 名字里含 `hair` 的部位**（`hairaho` 呆毛、`hairf/r/s/t` 走 `_yure_` 而非 `_yure_hair_` 的情况）。

收集完骨骼之后，代码会做一次：

```
bone_array[i] = bone_array[i].parent;
```

也就是把找到的 `_A_yure_` 骨骼**换成它们的父骨骼**当作模拟的根。所以你在这些部位做摇曳骨时，`_A_yure_` 骨骼**上面必须还有一级父骨骼**，而且这一级会跟着一起动。

呆毛之类的东西如果直接把 `_A_yure_` 骨骼挂在 `Bip01 Head` 下，那被拿去模拟的就是 `Bip01 Head` 本身 —— 后果可想而知。**中间一定要垫一根不参与其他用途的骨骼。**

### 裙子的命名

裙子最规矩，直接照抄官方：`Skirt01_A_yure_skirt_h_`、`Skirt02_A_yure_skirt_h_` …… 一直到 `Skirt12_A_yure_skirt_h_`，每一根是一条向下的骨链（也有不带 `_h_` 的老写法）。

KCES 的裙子用的是 Magica Cloth 2 的 `AutomaticMesh` 连接模式 —— 它会把相邻的骨链自动连成一张布料网格。所以**骨链的数量和分布要均匀**，稀疏或者不规则的话连出来的网格会很鬼畜。

<br>

## 二、`.menu` 要写什么

光有骨骼还不够，`.menu` 里要声明部件版本。要加的是两条命令：

| 命令 | 参数 | 作用 |
|---|---|---|
| `ver` | `<slotname>` `300` | 声明这是 KCES2 部件 |
| `skirt_phys` | `2` | 裙子专用，声明用新裙子物理 |

`ver` 也支持只带一个参数的 `ver 300` 写法。

### 这两条在两边的作用不一样

**COM3D2.5 侧**：这是 Magica Cloth 2 的总开关，不满足就退回老的 Dynamic Bone。

| 部位 | 启用 Magica Cloth 2 的条件 |
|---|---|
| 头发 | `ver` ≥ 300，或者 `ver` 在 100–199 之间且模型对象名含 `crc2_` |
| 裙子 | `.menu` 里写了 `skirt_phys 2`，或者对象名含 `crc2_` |
| 袖子 | 无条件（只有这一套实现） |
| 挂件 | `ver` ≥ 300，或者对象名含 `crc2_` |
| **全部** | **身体必须是 CRC（KCES）身体** |

最后那条是最硬的门槛：COM3D2.5 里如果角色用的是老 COM3D2 身体，整套 KCES 物理都不会启动，直接退回 `.phy` / `.col`。

**KCES2 侧**：四个部位识别到相应骨骼后都会初始化 Magica Cloth 2。装备后的画质设置再决定实际运行哪套模拟。KCES1 的情况见开头的对照表。

### ⚠ 坑 5：头发在 Full 档会按部件版本切换求解器

这条在 **KCES2 内部也成立**，不是只影响 COM3D2.5，很容易踩。

头发的 `ver ≥ 300` 会得到 KCES2 型标记 `IsOriginCRCPhysic`。普通装备时，只有 `ver` 在 `100–199`、头发物理类型为 `NONE` 的分支还会检查模型根对象名是否含 `crc2_` 作为兼容兜底。画质切换会用这个标记。

```csharp
Cloth.enabled = 档位 != Stop && (IsOriginCRCPhysic || 档位 != Full);
```

代进去看：

| 档位 | 被判为 KCES2 型的头发 | 其余头发 |
|---|---|---|
| `Stop` | 不动 | 不动 |
| `Simple` | Magica Cloth 2（碰撞降级为 `Point`） | **Magica Cloth 2**（碰撞降级为 `Point`） |
| `Full` | Magica Cloth 2，用你的设置 | **Magica Cloth 2 被禁用，退回一代摇曳骨** |

也就是说老头发会出现"低画质反而用新物理、高画质用旧物理"的诡异行为。做新头发**一定要写 `ver <slot> 300`**。

挂件分支不受影响（代码里 `IsOriginCRCPhysic` 直接写死为 `true`）；袖子和裙子有各自的判定，也不看 `ver`。

菜单内部的 `partsVer.item2` 也要保持一致。K1 徽标和旧发型物理文件的 `old_` 前缀看这个字段，装备时选择头发求解器看命令列表里的 `ver`。

<br>

## 三、游戏如何读取物理参数和碰撞器

### 最简单来说

- 在编辑器里打开 `.model`，看它里面的 **文件名（`Model.fileName`）**，去掉扩展名就是物理文件的基础名
- 头发和挂件找 `基础名.db2conf` 和 `基础名_col.dbcol`，同时还会查旧摇曳骨的 `基础名.dbconf`
- **参数和碰撞器分别查找，分别回退。** 可以只做自定义 `.db2conf`，让碰撞器用游戏默认值。也可以只做 `_col.dbcol`，沿用默认的摆动参数
- 自定义文件打进 MOD 的 `.aba`，由配套的 `.ct` 登记完整文件名。官方的默认文件可以从 `GameData/assets/partsmeta.aba` 取

下面按 **KCES2 1.36.5** 的读取顺序讲。习惯了 COM3D2 的话，可以对照第 6 课的 `.phy` / `.col` 流程。 [第 6 课　使用摇曳骨让物体有物理效果](../90135的COM3D2简明MOD教程/第6课--使用摇曳骨让物体有物理效果.md)

### 一件模型从装备到读取物理

1. **读模型。** 执行菜单的 `additem` 时，游戏用命令里的资源名加载 `.model`。例如 `additem hair_f044_90135_kces2.model hairF` 先找这个名字的模型资源。用来查默认物理的 MPN 由菜单类别传入。本例菜单类别为 `hairf`，装备槽名为 `hairF`。
2. **给模型的根对象取名。** `PartsModelManager.CreateModel` 读出模型内部的 `fileName`，去掉路径和扩展名，再加 `_SM_`。如果 `fileName` 是 `hair_f044_90135_kces2.model`，根对象就叫 `_SM_hair_f044_90135_kces2`。`modelName` 用来定位模型内部的渲染节点，`meshFileName` 用来找网格资源。物理的基础名由前面的 `fileName` 决定。
3. **检查摇曳骨。** `DynamicBoneMgr` 扫描模型的骨骼层级，用 `_yure_hair_`、`_yure_skirt_`、`_yure_sode` 等规则决定要建哪种物理组件。识别到可用骨链时，取根对象名并去掉 `_SM_`，把结果与对应后缀拼起来查文件。可以回到第一节核对骨骼和层级。
4. **查资源并读取。** `GameResource` 按拼出的文件名在已挂载资源里查找。读取时先尝试加载 AssetBundle 中的 `TextAsset`，再走游戏的原生文件系统。MOD 可以把物理文件和模型装进同一个包，也可以登记在另一个已加载的包中。游戏按文件是否存在选择下一级。专用文件已存在但解析报错时，先检查它是不是用工具写回的 KCES 原生格式。

把 `additem` 和打包后的模型资源名改成一致，游戏就能按新名字装备这个模型。**只要模型内部还写着 `hair_f044.model`，物理就仍会找 `hair_f044.db2conf` 等旧名字。** 改名时先在编辑器里确认 `fileName`，再核对下面几个文件。

~~~text
菜单 additem                         hair_f044_90135_kces2.model
.model 内部 fileName                 hair_f044_90135_kces2.model
运行时根对象                         _SM_hair_f044_90135_kces2
专用 Magica Cloth 2 参数             hair_f044_90135_kces2.db2conf
专用头身碰撞器                        hair_f044_90135_kces2_col.dbcol
专用旧摇曳骨参数                      hair_f044_90135_kces2.dbconf
~~~

### 头发和挂件的默认文件怎么选

装备时，游戏先查 `.dbconf` 和 `_col.dbcol`，初始化 Magica Cloth 2 后再查 `.db2conf`。找到碰撞器以后，头发和挂件会把支持的类型转给 Magica Cloth 2。玩家的物理档位决定最终由哪套模拟驱动骨骼。

以 **`ver 300` 的普通前发**为例，三个文件各走各的查找链。从左向右找，遇到存在的文件就选它来读取。

| 用途 | 专用文件 | 缺失时按顺序查找 |
|---|---|---|
| Magica Cloth 2 参数 | `基础名.db2conf` | `default_hairf.db2conf` → `default_yure.db2conf` → 游戏内置测试参数 |
| 头身碰撞器 | `基础名_col.dbcol` | `default_hairf_col2.dbcol` → `default_hairf_col.dbcol` → `default_yure_col.dbcol` |
| 旧摇曳骨参数 | `基础名.dbconf` | `default_hairf.dbconf` → `default_yure.dbconf` |

默认文件里的 `hairf` 来自部件的小写 MPN。下面这些文件可以在原版 `partsmeta.aba` 里找到。

| MPN | 默认 Magica Cloth 2 参数 | 新版头发优先查的默认碰撞器 |
|---|---|---|
| `hairf`（前发） | `default_hairf.db2conf` | `default_hairf_col2.dbcol` |
| `hairr`（后发） | `default_hairr.db2conf` | `default_hairr_col2.dbcol` |
| `hairs`（侧发） | `default_hairs.db2conf` | `default_hairs_col2.dbcol` |
| `hairt`（附加发） | `default_hairt.db2conf` | `default_hairt_col2.dbcol` |

普通摇曳骨挂件也会按 `default_<mpn>` 查找，碰撞器的槽位默认名用 `default_<mpn>_col.dbcol`。槽位文件缺失时，就会查对应的 `default_yure` 通用文件。新版头发的 `col2` 只插在**槽位默认碰撞器**这一步。自定义碰撞器仍然写 `基础名_col.dbcol`。

<details>
<summary>旧发型和男性发型的文件名变体</summary>

- **`old_`** 取决于游戏查到的菜单的 `partsVer.item2`，值在 `100–199` 时适用。专用文件先看 `old_基础名.xxx` 是否存在，存在就选它。走槽位默认文件时，直接查带 `old_` 的名字，例如 `old_default_hairf.db2conf`。若该默认文件缺失，就跳到 `default_yure.db2conf`，`.dbconf` 和 `_col.dbcol` 同理。
- **`_man`** 放在扩展名前。对男性角色，`.dbconf` 和 `_col.dbcol` 的专用与槽位默认候选名都会试 `_man`，有这个文件才选它。对 `.db2conf`，只有查到的菜单文件名含 `_mhair_` 时，才对槽位默认候选名试 `_man`。例如 `default_hairr_man.db2conf`。
- **`col2` 和 `_man` 一起用时**，先找存在的 `col2` 变体，再对选中的名字试 `_man`。例如默认后发碰撞器可以落到 `default_hairr_col2_man.dbcol`。
- **子部件菜单怎么找**。游戏优先取当前槽正在试穿的菜单，否则取已装备的菜单。主菜单名为空时，才去子槽里找匹配的菜单。`.db2conf` 还可以用规范化后的名字匹配子槽，例如去掉 `_i_` 或左右后缀。这个匹配是为了读菜单属性，物理文件的基础名仍取模型根对象。

</details>

### 裙子和袖子用同一个基础名，后缀不同

| 部位 | 先试专用文件 | 找不到时 |
|---|---|---|
| 新裙子参数 | `基础名.dsb2conf` | `default_skirt.dsb2conf` → 游戏内置测试参数 |
| 旧裙子参数 | `基础名.dsbconf` | `default_skirt.dsbconf`。旧裙子物理分支才查这类文件 |
| 袖子参数 | `基础名.dsl2conf` | `default_sleeve.dsl2conf` |
| 袖子碰撞器 | `基础名_col.dslcol` | `default_sleeve_col.dslcol` |

裙子的碰撞器由游戏代码生成。在 KCES2 中，袖子的参数使用 `.dsl2conf`。如果做的是 COM3D2.5 导入包，注意它的袖子碰撞器用 `基础名.dslcol`，KCES2 这里带 `_col`。两边的路径细节见附录。 [KCES 物理文件格式速查](<../../../附录/KCES 物理文件格式速查.md>)

### 实操从默认值起步

新头发先写 `ver 300`，保留原版或符合命名规则的骨链，装备后在 Full 档试摆动。要单独调前发，就从 `partsmeta.aba` 取 `default_hairf.db2conf` 和 `default_hairf_col2.dbcol`，分别改成你模型对应的专用名字。第三课的 `f044` 测试包带了专用的 `.db2conf` 和 `_col.dbcol`，旧参数文件则回退到 `default_hairf.dbconf`。旧头发在 Full 档用到旧摇曳骨时，可以用同样的方法为那套模拟单独调 `.dbconf`。挂件的旧参数通路和两种碰撞器的用法可结合第五、六节看。

在解包目录中，把原生物理文件放在 `TextAsset/` 再打包。编辑时用 `convert2json` 导出，改完用 `convert2mod` 写回。`.db2conf` 原生文件有长度前缀，内部是 LZ4 MessagePack 包装的 JSON 字符串。`_col.dbcol` 包装的是碰撞器对象。两种都要把写回的原生文件交给打包工具。

<br>

## 四、三条实操路线

### 骨骼命名

1. Blender 里加骨链，命名 `xxx_A_yure_001` 之类，至少两节（一节没法摇）
2. 刷权重，导出 `.model`（改过骨骼记得 Bone Data Source 选 Armature）
3. `.menu` 里加 `ver <slot> 300`，裙子再加 `skirt_phys 2`
4. 进游戏装备 —— 已经在用 Magica Cloth 2 了

这一步和 COM3D2 的流程几乎一模一样，只是骨骼命名和 `.menu` 多了一行。

### 从游戏文件里面拿一份参数

有两个来源：

**从官方资源里拿。** 用 [ABA_EXPLORER](https://github.com/MeidoPromotionAssociation/ABA_EXPLORER) 解包 `partsmeta*.aba`（物理配置属于 PartsMeta 类），官方所有部件的 conf 全在里面。这样能一次拿到很多份参考。

或者用 [MeidoSerialization](https://github.com/MeidoPromotionAssociation/MeidoSerialization)

```powershell
MeidoSerialization.exe unpackAba .\partsmeta.aba -o .\out
MeidoSerialization.exe convert .\out\TextAsset\xxx.db2conf    # 转成 xxx.db2conf.json
```

### 用编辑器改

用 [KCES MOD EDITOR](https://github.com/MeidoPromotionAssociation/KCES_MOD_EDITOR)打开 `.db2conf`

也可以用 MeidoSerialization 的命令行直接转成 `.db2conf.json` 手改再转回去。

<br>

## 五、参数怎么调

参数含义**直接查 [Magica Cloth 2 官方文档](https://magicasoft.jp/en/magica-cloth-2-2/)**，游戏没有改语义，所以插件的教程都能用。

几个和 MOD 关系最大的：

| 参数 | 作用 |
|---|---|
| `gravity` / `gravityDirection` | 重力大小和方向。这是"自然下垂"的来源 |
| `damping` | 阻尼。越大越"黏"，摆动衰减越快 |
| `radius` | 粒子半径。影响碰撞体积，别设太大 |
| `angleRestorationConstraint.stiffness` | 角度复原刚度。这是"回弹到原位"的力，头发挂件主要靠它 |
| `angleLimitConstraint.limitAngle` | 角度上限。防止骨骼翻折成鬼畜姿态 |
| `inertiaConstraint.movementInertia` / `rotationInertia` | 跟随角色移动 / 旋转的惯性 |
| `motionConstraint.useBackstop` | 打开后骨骼不许陷进身体，比碰撞器省事 |
| `colliderCollisionConstraint.mode` | 碰撞模式 `None` / `Point` / `Edge` / `Surface`，越往后越精确也越贵 |

大部分数值型参数都可以用**曲线**而不是单值，横轴是"骨骼在骨链上的深度"（0 = 根部，1 = 尖端）。比如让发梢比发根软，就把 `angleRestorationConstraint.stiffness` 设成从 1.0 降到 0.2 的曲线 —— 官方头发就是这么做的。

### ⚠ 坑 6：JSON 里一半的字段是无效的

这个坑很深，单独强调一下。

游戏加载 `.db2conf` 时，会先备份一批字段、用你的 JSON 覆盖、**然后把备份盖回去**。被盖回去的字段包括 
`clothType`、`sourceRenderers`、`meshWriteMode`、`paintMode`、`paintMaps`、`paintMapUvChannel`、`rootBones`、`connectionMode`、`rotationalInterpolation`、`rootRotation`、`updateMode`、`animationPoseRatio`、`reductionSetting`、`customSkinningSetting`、`normalAlignmentSetting`、`normalAxis`、`colliderCollisionConstraint.colliderList`、`colliderCollisionConstraint.collisionBones`、`selfCollisionConstraint.syncPartner`、`stablizationTimeAfterReset`、`blendWeight`、`cullingSettings`、`inertiaConstraint.anchor`、`inertiaConstraint.anchorInertia` —— **你在 JSON 里改这些完全没有效果**。

这既是坑也是好事：官方文件里那一大堆 `{"instanceID":-2507546}` 全是无意义的垃圾数据，你手写的时候随便填甚至留空数组都行。

完整的"有效 / 无效字段表"在附录里。

### ⚠ 坑 7：有几个参数被代码写死了

上面那批"改了没用"的字段里，有几个不是保持默认值，而是被**代码主动设成了特定值**。知道它们的实际取值才好理解为什么效果和 Magica Cloth 2 文档里说的不一样：

| 字段 | 头发（hairf/r/s/t） | 挂件 | 裙子 |
|---|---|---|---|
| `clothType` | BoneCloth | BoneCloth | BoneCloth |
| `connectionMode` | `Line`（各骨链独立） | `Line` | **`AutomaticMesh`**（骨链互相连成网格） |
| `rootRotation` | 文档默认 0.5 | **强制 1.0** | 0.5 |
| `rotationalInterpolation` | 默认 0.5 | **强制 1.0** | 0.5 |
| `normalAxis` | `hairf` 为 `Up` | 默认 | 默认 |
| `normalAlignmentSetting` | `hairf` 为 `None`，其余 `BoundingBoxCenter` | `BoundingBoxCenter` | `None` |
| 相机剔除 | 按渲染器自动剔除，重置式 | 不设置 | 按渲染器自动剔除 |
| 距离剔除 | **15 米外停止模拟** | 不设置 | **20 米外停止模拟** |

`rootRotation` / `rotationalInterpolation` 被拉满到 1.0 意味着**挂件跟随根骨骼旋转的程度是最大的**，想让挂件"更独立于根骨骼"是做不到的。

### ⚠ 坑 8：挂件只写回旋转，不写回位置

每帧模拟完，游戏要把虚拟骨骼的结果抄回你的真骨骼。两种部位抄的东西不一样：

| 部位 | 抄回什么 |
|---|---|
| 头发（`hairf` / `hairr` / `hairs` / `hairt`） | `localPosition` + `localRotation` |
| 挂件等其他部位 | **只有 `localRotation`** |

所以挂件的骨链长度是恒定的，只会转不会伸缩。`tetherConstraint.distanceCompression`、`distanceConstraint.stiffness` 这类"允许骨骼被压缩/拉开"的参数在挂件上看不到位移效果，只会间接影响旋转。想做"能被压扁的挂件"目前做不到。

另外模拟期间虚拟骨骼的 `localScale` 每帧会被强制设成 1，所以别指望用缩放做效果。

### ⚠ 坑 9：调参一定要在 Full 画质档测试

玩家设置里有"头发 / 身体 / 服装 / 挂件"四个物理画质档位：

- `Stop` —— 完全不动
- `Simple` —— **会把碰撞模式强行覆写成 `Point`**
- `Full` —— 用你文件里的设置

在 `Simple` 档下测试的话，你精心调的 `Edge` / `Surface` 碰撞会被降级，看到的效果不是最终效果。

<br>

## 六、碰撞器 —— 老技巧部分失效

Magica Cloth 2 的碰撞器**不是**从 `.db2conf` 的 JSON 里读的（那个字段无效），而是从碰撞器文件转换过来的。碰撞器文件有两个：

| 文件 | 给谁用 |
|---|---|
| `<基础名>_col.dbcol` | 头发 / 挂件 |
| `<基础名>_col.dslcol` | 袖子 |

两者**内部格式完全一样**（同一个 `DynamicBoneColliderData`），差别在游戏怎么用它们。先看头发挂件的 `.dbcol`：

| `.dbcol` 里的类型 | 结果 |
|---|---|
| 胶囊 `Capsule` | ✅ 转成 `MagicaCapsuleCollider` |
| 随体型变化的胶囊 `MaidPropCol` | ✅ 转成 `MagicaCapsuleCollider` |
| 球 `Sphere` | ✅ 转成 `MagicaSphereCollider` |
| **平面 `Plane`** | ❌ **直接丢弃** |

**第 6 课里那个"平面碰撞器 + 约束边界 Inside 把丝带圈在范围内"的技巧，在头发挂件上失效了。**

替代方案是用 `motionConstraint`：

- `useMaxDistance` + `maxDistance` —— 限制骨骼离初始位置的最大距离，效果类似
- `useBackstop` + `backstopRadius` / `backstopDistance` —— 不许陷进身体

### ⚠ 坑 10：袖子的 `.dslcol` 规则不一样

袖子是**直接**建 Magica Cloth 2 碰撞器的，不经过中转，所以支持的类型反而不同：

| 类型 | `.dbcol`（头发挂件） | `.dslcol`（袖子） |
|---|---|---|
| 胶囊 / 球 | ✅ | ✅ |
| **平面 `Plane`** | ❌ 丢弃 | ✅ **可用** |
| **`MaidPropCol`** | ✅ | ❌ 静默忽略 |
| 用 `limbEnableList` 关掉肢体碰撞器 | ❌ 无效 | ✅ 有效 |

所以：**平面碰撞器在 KCES 里唯一还能用的地方是袖子。**

### 肢体碰撞器基本上关不掉

身上那 8 个肢体碰撞器（上臂、小臂、大腿、小腿 × 左右）是全局定义在 `limbconf.limbcol` 里的，MOD 改不了参数。

`_col.dbcol` 里有个 `limbEnableList` 看起来能逐个开关，但翻代码会发现 `isEnable` **只被一代自研摇曳骨的粒子碰撞循环读取**，从来没写到 Magica 碰撞器的 `enabled` 上。也就是说**头发挂件在 Magica Cloth 2 下这 8 个碰撞器恒定全开**。只有袖子（`.dslcol`）真的会应用这个开关。

### 裙子的碰撞器完全不能自定义

裙子不读任何碰撞器文件。它的碰撞器全部由代码硬编码在 `Bip01 Spine`、`Bip01 Pelvis`、大腿、小腿、`Hip_L`、`Hip_R` 上生成，碰撞模式固定 `Edge`。想改只能改参数（`radius`、`friction` 之类），碰撞器本身动不了。

<br>

## 七、怎么确认它真的加载了

可以先用 `inspectKcesCatalog` 检查模组的 `.ct` 是否登记了预期的文件名，再看游戏的 `Player.log`。下面几条日志能定位不同的失败环节。

| 日志里出现 | 含义 | 怎么办 |
|---|---|---|
| `MagicaCloth2物理の挙動設定ファイル[xxx]が存在しませんでした（デフォルトもない）テスト用設定を読み込みます` | 你的 `.db2conf` 和所有默认文件都没找到，现在用的是代码里硬编码的测试参数 | 查看 `.model` 内部的 `fileName`，核对拼出的文件名和 `.ct` 索引 |
| `にMagicaCloth2物理用の設定ファイルがありません。テスト用設定を適用します。` | 裙子的专用和默认 `.dsb2conf` 都没找到 | 按第三节核对文件名和索引 |
| `のmenuがみつかりませんでした（ボーン名：…）髪の場合正しい物理設定ファイルが読み込めなくなっている場合があります` | 找不到部件对应的 `.menu`，头发可能读错物理文件（KCES2 1.36.0 新增的提示） | 检查 `.menu` 和 `.model` / 对象名的对应关系 |
| `モデル名の正規化解決を行いました: menu:…` | 用规范化后的名字匹配到了子槽菜单 | 这条日志说明菜单找到了。专用物理是否命中，要核对日志里的 `partsName` 和索引 |
| `xxx は存在しません` | 连默认文件都加载失败 | 一般是打包/命名问题 |

成功加载专用文件，或回退后成功加载默认文件，通常都没有提示。物体不动时，先核对第一节的骨骼规则和物理档位。要区分专用配置和默认配置，可以临时只改一个容易看出差异的参数，再用同一角色和动作在 Full 档对照。默认文件会缓存，重新打包后重启游戏再检查。

日志文件是 Unity 标准的 `Player.log`，Windows 上一般在 `%USERPROFILE%\AppData\LocalLow\<公司名>\<产品名>\` 下（具体文件夹名以你的安装为准，我没有逐一确认）。

<br>

## 八、和 COM3D2 的差异汇总

给从 COM3D2 转过来的人一张对照表：

| | COM3D2 | KCES / COM3D2.5(CRC) |
|---|---|---|
| 物理插件 | Dynamic Bone | Magica Cloth 2 |
| 参数文件 | `.phy`、裙子 `.psk` | `.db2conf`、`.dsb2conf`、`.dsl2conf` |
| 碰撞器文件 | `.col` | 头发挂件 `_col.dbcol`、袖子 `_col.dslcol` |
| 文件格式 | 自有二进制 | int32 长度 + MessagePack(LZ4) |
| 挂件骨骼命名 | `_yure_soft_001` 可以 | 必须 `_A_yure_` 或 `_yure_soft_00a` |
| 袖子物理 | 无（当普通摇曳骨） | 独立的 `_yure_sode` 体系 |
| 平面碰撞器 | ✅ 支持 | ❌ 头发挂件被丢弃，仅袖子可用 |
| 曲线参数 | 有限支持 | 几乎所有数值都能用曲线 |
| 自碰撞 | 无 | ✅ `selfCollisionConstraint` |
| 风 | 无 | ✅ `wind` |
| 视距剔除 | 无 | ✅ 自动（头发 15 米、裙子 20 米外停算） |
| 挂件位移 | 骨骼位置会被写回 | ❌ 只写回旋转 |
| 游戏内编辑器 | DynBoneEdit | **暂时没有** |
| 外置编辑器 | COM3D2 MOD EDITOR | KCES MOD EDITOR（开发中） |
| 必须的 `.menu` 声明 | 无 | `ver ≥ 300`、裙子 `skirt_phys 2` |

<br>

## 待续

KCES 的 MOD 制作整体上还在摸索期，这一课先把物理这块已经确认的信息记下来。

MOD 的整体结构（打包、`.menuassets` / `.model` 这些格式、MOD 放哪、和 COM3D2 的全面对照）见 [第 1 课](./第1课--KCES的MOD结构和与COM3D2的区别.md)。

物理这块接下来要研究的：

- 实机验证本课的命名规则，特别是袖子的 `_A_yure_sode` 和呆毛的父骨骼要求
- 裙子 `AutomaticMesh` 对骨链分布的具体要求（几根、间距多少才不鬼畜）
- 乳摇 / 腹摇（`BoneSpring` 类型）能不能被 MOD 影响
- 写一个游戏内实时调参的 BepInEx 插件（`SerializeData` 是公开字段，改完调 `SetParameterChange()` 就生效，理论上比当年戳 Dynamic Bone 简单）

有进展会继续更新。（也许）
