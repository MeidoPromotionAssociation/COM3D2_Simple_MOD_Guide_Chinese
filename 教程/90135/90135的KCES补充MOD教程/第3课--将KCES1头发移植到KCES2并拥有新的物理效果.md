# 第 3 课　将 KCES1 头发移植到 KCES2 并拥有新的物理效果

上一课看不懂？ 没关系，我们来实操吧。

这一课用「ラウンドカジュアル　前髪」`hair_f044_i_.menu` 做一份的 KCES2 前发。 因为这个是 KCES1 版本的，没有 Magica Cloth 2 海飞丝那种感觉。

原件在 `parts_dlc068.aba`，新版前发的配色写法参考 `parts_remake_crc.aba` 里的 `crc2_hair_f015_i_.menu`。

保留 `f044` 的发型、UV、长度调节和饰品挂点，用原贴图制作新版调色层，并接上 Magica Cloth 2。

- 第一次解包、改 JSON、打包可以先看 [第 1 课　KCES 的 MOD 结构](./第1课--KCES的MOD结构和与COM3D2的区别.md)
- 摇曳骨命名和物理参数可查 [Magica Cloth 2 教程](./第2课--在KCES中使用MagicaCloth2让物体有物理效果.md) 和 [KCES 物理文件格式速查](<../../../附录/KCES 物理文件格式速查.md>)
- 命令编号和参数可查 [KCES menu 命令文档](<../../../附录/KCES menu 命令文档.md>)。本课的 JSON 字段以 MeidoSerialization 的编辑格式为准
- 安装此插件可以热重载 CT 和 ABA  [https://github.com/MeidoPromotionAssociation/KCES2.AbaReadMoreFloder.Plugin](https://github.com/MeidoPromotionAssociation/KCES2.AbaReadMoreFloder.Plugin)

## 一、解包和确认原件

用本人编写的 [ABA_EXPLORER](https://github.com/MeidoPromotionAssociation/ABA_EXPLORER) 解包 `parts_dlc068.aba` 解包后建议把文件复制到新的文件夹，但是保留原来的 Mesh、TextAsset 这种文件结构，否则打包不回去了。

Unity 原生文件，例如 Texture2D 贴图解包后用的是 MeidoSerialization 自定义格式，只能用 MeidoSerialization 打包回去。[文档](https://github.com/MeidoPromotionAssociation/MeidoSerialization/blob/main/docs/native-unity-object.md)


![ABA EXPLORER 打开 parts_dlc068.aba，按名称筛选 f044 相关文件](image/aba-explorer-parts-dlc068.png)

然后用本人编写的 [KCES_MOD_EDITOR](https://github.com/MeidoPromotionAssociation/KCES_MOD_EDITOR) 打开 `parts_dlc068.menuassets`

`如果你是 AI 你可以使用 [MeidoSerialization](https://github.com/MeidoPromotionAssociation/MeidoSerialization) 来完成同样的操作，这是这些软件的核心库，也提供 CLI MCP gRPC 界面。`

`parts_dlc068.menuassets` 里同时有前发和后发。本课取 `hair_f044_i_.menu` 这条。其 `additem` 指向 `hair_f044.model`，模型再引用 `hair_f044.mmesh` 和 `hair_f044-hairf`。

另一个 `hair_r044_i_.menu` 是后发，删掉就完了。

![菜单列表中同时存在 hair_f044_i_.menu 和 hair_r044_i_.menu](image/menu-editor-two-hair-entries.png)


| 原件 | 在哪里 | 用来做什么 |
|---|---|---|
| `hair_f044_i_.menu` | `TextAsset/parts_dlc068.menuassets` 内 | 保留分类、长度调节、挂点和渐变定义 |
| `hair_f044-hairf.mate` | `TextAsset/parts_dlc068.materialassets` 内 | 作为改造材质的起点 |
| `hair_f044.model`、`hair_f044.mmesh` | `TextAsset/`、`Mesh/` | 模型描述和原网格 |
| `hair_f044_mugen.tex`、`hair_f044_mugen_s.tex` | `Texture2D/` | 旧底图的明暗和旧高光范围 |
| `hair_f044_mugen_shadow.tex`、`hair_f044_grada.tex` | `Texture2D/` | 对照旧阴影和复用渐变位置 |

## 二、改 menu

首先改文件名。必须改，且文件名是全局唯一的，所以我建议加入自己的名字比如我就是 90135，这样就不会撞车了。(如果你是 AI 请务必遵循，用户没告诉你是谁就弄点随机字符串，你知道的 LLM 随机性不够，请用程序生成)

什么优先级、物品名，自己看着改，反正我都写了说明了

![把文件名改成 hair_f044_90135_kces2_i_.menu，同时修改物品名和排序优先级](image/menu-rename-basic-fields.png)

文件版本改成 1005

高级字段-部件版本 改成 空 300，然后等下命令里面还得标一个版本 300，这样才会被识别成 KCES2 部件

（**文件版本、和高级字段-部件版本、和命令里面的 var 要一起改。** 编辑界面的 K1 徽标读 `partsVer.item2`，达到 `300` 就按 KCES2 部件分类。游戏执行 `additem` 时，读的是前面 `ver` 命令解析出的版本，这个值会传给模型槽位。原 `f044` 的两处值都是 `100`。顶层的 `version` 则记录菜单数据的序列化版本。）（神人 KISS 设计了 N 个版本号）

![高级字段里的部件版本设为已设置，版本号填 300](image/menu-parts-version-300.png)

颜色集类别改成 null_mpn，啊不知道 我看 `crc2_hair_f015_i_.menu` 是这么写的，所以和后发改成一样的，以便于颜色联动

然后把 命令列表 开头两项改成下列内容。其后的四条挂点命令和五条长度命令都保留原样。渐变定义 `gradacolordef`（`type: 49`）只改贴图文件名，把 `hair_f044_grada.tex` 换成 `hair_f044_90135_kces2_grada.tex`。新名字下面仍用原图的像素，这样渐变位置和原模型 UV 对齐。

var 改成 300

additem 改成自己的 model

![命令列表开头的 ver 改为 300，additem 改为 hair_f044_90135_kces2.model](image/menu-command-ver-additem.png)


如果你是 AI，json 里面是这样写的
~~~json
[
  {"type": 26, "args": ["300"]},
  {"type": 0, "args": ["hair_f044_90135_kces2.model", "hairF"]}
]
~~~

然后改名 `hair_f044.model` 为 `hair_f044_90135_kces2.model`。在编辑器里打开它，把文件名（`fileName`）设为 `hair_f044_90135_kces2.model`，网格文件名（`meshFileName`）设为 `hair_f044_90135_kces2.mmesh`，材质文件名列表（`materialFileName`）填 `["hair_f044_90135_kces2-hairf"]`。

![model 元数据里的文件名、mesh 文件名和材质文件名都换成新基础名](image/model-rename-fields.png)

把 `hair_f044.mmesh` 复制到打包目录的 `Mesh/` 下，改名为 `hair_f044_90135_kces2.mmesh`。对应的 `.mate` 条目在 `.materialassets` 里，第四节会改。

## 三、把旧贴图拆成能联动的图层

旧版本的头发用 `LinkColor=hairf,基本` 和 `LinkColor=hairf,輪郭` 让基础色和轮廓色参与整头调色。

它只有这两个可联动层，阴影、反光大多画在旧底图里。新版的 KCES2 头发把颜色和强度的控制接到统一发色上，再用各自的灰度和 Alpha 决定效果落在哪些像素。

所以就算新旧两款头发用了同一个预设，也可能因贴图覆盖范围不同而有色差。

![KCES MOD EDITOR 中的基础色和轮廓色命令](image/menu-base-and-line-tex-commands.png)


### 先认清旧贴图

这里比较复杂，你可以让 GPT-6.2-sol 级别的 AI 来搞定，deepseek-v4.1-flash 这种不太行。

用 MeidoSerialization 的 `convert2image` 把下面四张 TEX 导出为 PNG。把它们按原尺寸叠到同一个绘图文件里，切换图层时，发片边缘应该在同一个位置。原版 `f044` 的这四张图都是 1024×1024。随便找个改图软件编辑，比如用 [Photopea](https://www.photopea.com/) 或 Photoshop 编辑。

| 原来的 TEX | 在旧发型里做什么 | 移植时怎么用 |
|---|---|---|
| `hair_f044_mugen.tex` | 灰度底图，旧版用它做 `_MainTex` 和 `_OutlineTex` 的调色底稿。发丝的明暗和部分亮带都画在里面 | 用发片轮廓定位，用灰度提取一深一浅两张阴影蒙版。亮带也可以拿来找反光位置 |
| `hair_f044_mugen_shadow.tex` | 旧材质的 `_ShadowTex`。这个发型上，它大部分区域的亮度约为 `_mugen` 的一半 | 作为旧阴影的位置参考。新版材质将 `_ShadowTex` 清空，用独立的 `1影`、`2影` 图层来画出层次 |
| `hair_f044_mugen_s.tex` | 旧材质的 `_HiTex`，亮斑和亮带的范围主要存在 Alpha 通道 | 把 Alpha 复制给新 `_hi`。在软件里只看 RGB，会看到一张几乎通体浅灰的图 |
| `hair_f044_grada.tex` | `gradacolordef` 读取的渐变位置图。它的彩虹图案告诉游戏，同一发片的各处取渐变条上的哪个位置 | 原 UV 沿用时，把导出的 PNG 另存为 `hair_f044_90135_kces2_grada.png`，保留 RGBA，再和其他 PNG 一起用 `convert2texture2d` 生成新 TEX。把 `gradacolordef` 里的引用同步改成 `hair_f044_90135_kces2_grada.tex` |

下面是这款发型的实际贴图缩略图。第一排是旧素材。标了 **Alpha** 的几张把透明度单独显示成灰度，黑色处不叠加该效果，越白叠加越强。`_mask` 显示的是 RGB，灰度表示发束编号。

![f044 旧贴图与新版调色贴图对照，每张图标注了显示的 RGB 或 Alpha 通道](image/hair-f044-color-layers.png)

### 整体调色的七张图怎么画

**底色和轮廓先看 RGB。阴影、反光和高光先画 Alpha，再选叠加层的灰度。** 游戏用预设给各层上色，所以先做中性的灰度底稿比较容易和其他 KCES2 头发配色。同一预设下，如果某款前发的阴影覆盖更大，前后发仍可能看起来深浅不同。

| 新 TEX 后缀 | 进游戏会影响哪里 | RGB 和 Alpha 怎么改 |
|---|---|---|
| `_base.tex` | `基本`。决定头发表面的基础明暗，是其他色层往上叠的底图 | 按旧图的 UV 岛或 Blender 导出的 UV 线框填中灰。本例起步用 RGB `212,212,212`（`#D4D4D4`），Alpha `255`。整片底色都偏暗时，再统一提高 RGB |
| `_line.tex` | `輪郭`。只给描边提供颜色底图 | 先复制 `_base`，保留不透明度。轮廓太黑时提高灰度。描边宽度由材质线宽控制，官方参考款还可以用 `_linewidth.tex` 按位置控制 |
| `_s1.tex` | `1影`。面积较大的第一层阴影，常见于发片背光侧和被遮住的部分 | RGB 先用 `125`（`#7D7D7D`）。从旧底图提取较暗的区域到 Alpha，保留灰阶过渡。全头发色发闷时，先降低这张的 Alpha |
| `_s2.tex` | `2影`。发根、重叠缝和发束深处的第二层阴影 | RGB 先用 `64`（`#404040`）。Alpha 只留比 `_s1` 更窄、更深的部分。发根像涂了一块黑色时，缩小范围或降低蒙版强度 |
| `_hiref.tex` | `照り返し`。发丝表面一片较宽的柔和反光 | RGB 可用 `212`。从旧底图较亮的位置画软边 Alpha，或按发束走向手画亮带。反光像白边时，收窄亮带并降低 Alpha |
| `_skinref.tex` | `肌照り返し`。靠近脸的发片上，可用发色预设独立控制的反光 | RGB 可用 `212`。用 Alpha 只罩住靠脸的发片，`f044` 可以从两侧刘海试起。颜色由预设控制，PNG 先用中灰 |
| `_hi.tex` | `ハイライト`。比 `_hiref` 更集中、更亮的亮斑或细亮带。本例还把它用作材质的 `_HiTex` | 用白色作 RGB，把旧 `_mugen_s` 的 Alpha 复制过来。想移动亮带就移动 Alpha 上的笔触。菜单合成层和材质高光都引用它，改图时两处都会受影响 |

以 `_s1` 为例，在 Photopea 里新建一层填满 `#7D7D7D`，给它加一个栅格蒙版。另复制一张旧 `_mugen`，选中图像后反相并调色阶，让原先较暗的部位变成蒙版里的浅灰，原先的亮带接近黑色。把这张灰度图粘到栅格蒙版里，画笔在蒙版上补白会加强阴影，补黑会擦掉阴影。发片外面也用黑色蒙版，只在 UV 岛边缘留一点扩边。新建 `_s2` 时可以复制这张蒙版，再用色阶把范围收窄到最深的部分。

做 `_hi` 时，在图层面板按住 Ctrl 点旧 `_mugen_s` 的图层缩略图，可以按原透明度载入选区。用这个选区给一张白色填充层加蒙版。导出前隐藏旧图和背景，只显示要导出的图层，选支持透明度的 PNG。以 `_s1` 为例，一个像素的 RGB 都是 `125` 时，Alpha 为 `0` 就不叠加，Alpha 为 `128` 则部分叠加。直接把透明像素涂成不透明的黑色，会给基础色叠上一块黑。

把各张 PNG 保存成 `hair_f044_90135_kces2_*.png`，渐变位置图也用这个前缀。换名后的 PNG 重新生成 TEX，文件名和 Texture2D 对象名就会一起更新。在工具目录运行下列命令，按实际位置换掉 PNG 路径。转换结果是同名的 KCES Texture2D 文件。后面的打包命令也能批量转换。

~~~powershell
.\MeidoSerialization.exe convert2texture2d .\hair_f044_90135_kces2_s1.png --mipmap none
~~~

（我看 crc2_hair_f015 也没有 mipmap）

### 把贴图接到菜单上

按命令列表的顺序看，先用 `gradacolordef` 登记渐变，再用两条 `tex` 设底色和轮廓，接着用五条 `テクスチャセット合成` 把阴影、反光和高光叠到头发表面。想让每束头发都能单独调色，再在最后加 `房tex`。第四节的材质负责模型加载时使用的贴图，这里的命令在装备后执行，负责替换贴图、叠加和发色联动。

#### `gradacolordef` 登记渐变

第二节保留的这条命令把前发的渐变存为一个叫 `髪色` 的定义。后面的底色、轮廓和合成层都按这个名称找到渐变位置图。这里只换第三个参数的文件名，其他参数沿用原 `f044`。

~~~json
{
  "type": 49,
  "args": [
    "hairF",
    "髪色",
    "hair_f044_90135_kces2_grada.tex",
    "0.0~1.0",
    "0.0:0.0~0.0:0.0",
    "H=0,S=100,L=255,C=85~H=228,S=100,L=255,C=85"
  ]
}
~~~

树形缩进是这样写的：

JSON 里面的 type 49 是命令的枚举号，编辑器页面按 Ctrl+ 空格 可以呼出自动补全，上面有写是几号

```
gradacolordef
	hairF
	髪色
	hair_f044_90135_kces2_grada.tex
	0.0~1.0
	0.0:0.0~0.0:0.0
	H=0,S=100,L=255,C=85~H=228,S=100,L=255,C=85
```


| 参数 | 本例的含义 |
|---|---|
| `hairF`、`髪色` | 在前发槽登记名为 `髪色` 的渐变定义 |
| `hair_f044_90135_kces2_grada.tex` | 每个位置从渐变上取哪一段，由这张位置图决定 |
| `0.0~1.0` | 两个渐变点的位置，分别在渐变条的两端 |
| `0.0:0.0~0.0:0.0` | 两个渐变点各自的范围参数，本例保留原值 |
| `H=…~H=…` | 两个点的默认色值，`H`、`S`、`L`、`C` 分别是色相、饱和度、亮度和对比度 |

#### `tex` 设置基础色和轮廓色

两条 `tex`（`type: 24`）的开头都是 `hairf`、`0`，意思是修改前发槽的第一个材质。第一条把 `_base.tex` 接到 `_MainTex`，用于发片表面。第二条把 `_line.tex` 接到 `_OutlineTex`，用于描边。文件名后的 `GRADA_COLOR|MUGEN_COLOR` 和 `grada|mugen` 是这套发色的模式参数，沿用官方示例，可以用整片统一发色，也可以切到渐变。

例如 `基本:LinkColor=hairf,基本`，冒号前的 `基本` 是当前贴图的颜色层名，等号右侧的 `hairf,基本` 指前发的 `基本` 色层。用 `LinkColor` 时，当前贴图跟随那个颜色。轮廓的写法同理，引用的是 `輪郭`。

#### `テクスチャセット合成` 把五张效果图叠到表面

五条命令都用 `type: 31`。以 `_s1.tex` 为例，开头的 `hairf`、`0`、`_MainTex` 指定要叠到前发第一个材质的主贴图上。后面的参数从左到右这样读。

| 参数 | 本例怎么用 |
|---|---|
| 贴图文件名前的 `100` | 外层组号。五张效果图都放进同一组，所以这五条这里都填 `100` |
| `_s1.tex`、`AlphaDstAlpha` | 指定要叠哪张图，并用会参考叠加目标 Alpha 的混合模式。贴图自身的 Alpha 还决定本层哪些地方有效 |
| `GRADA_COLOR` 加 `MUGEN_COLOR` | 给这一层接上渐变或整片统一发色的模式，JSON 里用竖线连接 |
| 发色类型后的 `100` | 组内顺序。同一组里由小到大叠，`_s1` 为 `100`，`_s2` 为 `200`，两层反光为 `300`、`400`，高光最后用 `500`。同一个组号和顺序号组合会覆盖之前占用该位置的层 |
| `髪色` | 引用前面登记的渐变定义 |
| `1影:LinkColorAlpha=hairf,1影` | 把当前层命名为 `1影`，同时引用前发 `1影` 的颜色和整层强度。每个像素覆盖多少仍由贴图 Alpha 决定 |

想把第一层阴影变淡，直接调 `1影` 的强度，或者降低 `_s1.png` 的 Alpha。组号和组内顺序按示例保留。

在 KCES MOD EDITOR 里可以按下面的命令列表填写。接着是两条 `tex` 和五条合成命令的 JSON 写法。

![テクスチャセット合成命令的写法，_s1 与 _s2 的叠加顺序分别是 100 和 200](image/menu-texture-set-s1-s2.png)

~~~json
[
  {"type": 24, "args": ["hairf", "0", "_MainTex", "hair_f044_90135_kces2_base.tex", "GRADA_COLOR|MUGEN_COLOR", "grada|mugen", "髪色", "基本:LinkColor=hairf,基本"]},
  {"type": 24, "args": ["hairf", "0", "_OutlineTex", "hair_f044_90135_kces2_line.tex", "GRADA_COLOR|MUGEN_COLOR", "grada|mugen", "髪色", "輪郭:LinkColor=hairf,輪郭"]},
  {"type": 31, "args": ["hairf", "0", "_MainTex", "100", "hair_f044_90135_kces2_s1.tex", "AlphaDstAlpha", "GRADA_COLOR|MUGEN_COLOR", "100", "髪色", "1影:LinkColorAlpha=hairf,1影"]},
  {"type": 31, "args": ["hairf", "0", "_MainTex", "100", "hair_f044_90135_kces2_s2.tex", "AlphaDstAlpha", "GRADA_COLOR|MUGEN_COLOR", "200", "髪色", "2影:LinkColorAlpha=hairf,2影"]},
  {"type": 31, "args": ["hairf", "0", "_MainTex", "100", "hair_f044_90135_kces2_hiref.tex", "AlphaDstAlpha", "GRADA_COLOR|MUGEN_COLOR", "300", "髪色", "照り返し:LinkColorAlpha=hairf,照り返し"]},
  {"type": 31, "args": ["hairf", "0", "_MainTex", "100", "hair_f044_90135_kces2_skinref.tex", "AlphaDstAlpha", "GRADA_COLOR|MUGEN_COLOR", "400", "髪色", "肌照り返し:LinkColorAlpha=hairf,肌照り返し"]},
  {"type": 31, "args": ["hairf", "0", "_MainTex", "100", "hair_f044_90135_kces2_hi.tex", "AlphaDstAlpha", "GRADA_COLOR|MUGEN_COLOR", "500", "髪色", "ハイライト:LinkColorAlpha=hairf,ハイライト"]}
]
~~~

发色层名要照抄游戏中的日文。参考款前发用的是 `肌照り返し`。某些后发另外使用 `裏照り返し`，移植前发时应以官方前发的命令为准。

### 想独立染发束，再补一张分区蒙版

整头颜色跟随预设靠的是前面的七张图和 `LinkColor`、`LinkColorAlpha`。按束单独换色时，再加 `hair_f044_90135_kces2_mask.tex` 和下面的 `房tex` 命令。

把原网格的 UV0 线框放到绘图软件最上层作参考。按 Blender 里的权重组，把由 `F01a/F01b` 至 `F05a/F05b` 分别主导的 UV 岛归到五束。同一束的各个岛都填同一个灰度。以第一束为例，在成图中把它的发片填成 RGB `25,25,25`（`#191919`），Alpha 填 `255`。其余四束分别填 `75、125、175、225`，背景填 `0`。灰度在这里是区域编号，跨束边界要硬，使用无压缩 RGBA32、单级 mip 来保住灰度。

`房tex`（`type: 62`）每执行一次，就给前发槽建立一个可独立调色的分区。命令用灰度蒙版选中发束，再在选中的范围里分别合成基础色、阴影、反光和高光。

| 参数 | 本例怎么用 |
|---|---|
| `hairf` | 把分区加到前发槽，游戏会合成到该槽第一个材质的 `_MainTex` |
| `0=房1` | `0` 是分区索引，`房1` 是编辑界面显示的名称。每束头发用独立索引 |
| `hair_f044_90135_kces2_mask.tex` | 读取分区用的灰度蒙版 |
| `25#10` | 选择灰度中心 `25`、容差 `10` 的像素，也就是约 `15–35` 这一档 |
| `基本=…_base.tex`、`1影=…_s1.tex` 等 | 指定这一束的每个色层用哪张 TEX。按列表顺序叠加，本例先放 `基本`，其余层复用它选中的范围。色层名照抄前发预设，游戏用它们找各层的默认配色 |

把 `房tex` 放在整体调色命令之后。复制下面这条命令四次，将索引和名字依次改成 `1=房2`、`2=房3`、`3=房4`、`4=房5`，匹配灰度改为 `75#10`、`125#10`、`175#10`、`225#10`。五束复用同一套 TEX。进游戏给每束单独换一个显眼的颜色，就能找出灰度填错的 UV 岛。

![两条房tex 命令，分区索引 0=房1 和 1=房2，匹配灰度分别是 25#10 和 75#10](image/menu-hair-bundle-tex-commands.png)

~~~json
{
  "type": 62,
  "args": [
    "hairf", 
    "0=房1", 
    "hair_f044_90135_kces2_mask.tex", 
    "25#10",
    "基本=hair_f044_90135_kces2_base.tex",
    "1影=hair_f044_90135_kces2_s1.tex",
    "2影=hair_f044_90135_kces2_s2.tex",
    "照り返し=hair_f044_90135_kces2_hiref.tex",
    "肌照り返し=hair_f044_90135_kces2_skinref.tex",
    "ハイライト=hair_f044_90135_kces2_hi.tex"
  ]
}
~~~

### 对照官方头发时还会遇到这些 TEX

| TEX | 用处和改法 |
|---|---|
| `_linewidth.tex` | 官方前发 `f015` 用 `_OutlineWidthSampler` 按位置调线宽。想局部改线宽时，按 UV 画灰度图并接到这个属性。本例用材质的固定线宽 |
| `_hiref2.tex`、`_mask_inner.tex` | 在参考后发 `r236` 上，前者是 `裏照り返し` 的合成层，按 `_hiref` 的方式画 RGB 和 Alpha。后者另给内层染色划区，按 `房tex` 实际填写的灰度画。新版前发的 `肌照り返し` 是另一层 |
| `_form.tex` | HairMake 用的发型制作遮罩，由 `exportModelFormTextureName` 引用。做普通配色和发束染色时用前面的贴图即可 |
| `toondressa_shadow.tex` | 游戏共用的卡通阴影色阶，材质的 `_ShadowRateToon` 和 `_OutlineToonRamp` 都会引用，本例沿用游戏资源 |

## 四、把材质指向新图层

复制原 `parts_dlc068.materialassets` 为 `parts_f044_90135_kces2.materialassets`。

打开一样的更改文件名，把后发的 mate 删掉

点一下改成 KCES2 布局按钮

![材质编辑器的索引数组宽度已是 KCES2（10 槽），右侧按钮可改回 KCES 布局](image/material-editor-kces2-layout.png)

然后更改纹理属性

| 纹理属性编号 | shader 属性 | 修改后的文件名 |
|---|---|---|
| `0` | `_MainTex` | `hair_f044_90135_kces2_base` |
| `3` | `_ShadowTex` | `null`，阴影改由菜单层合成 |
| `4` | `_ShadowRateToon` | `toondressa_shadow` |
| `8` | `_HiTex` | `hair_f044_90135_kces2_hi` |
| `9` | `_OutlineTex` | `hair_f044_90135_kces2_line` |
| `10` | `_OutlineToonRamp` | `toondressa_shadow` |

材质属性中的贴图名采用无后缀形式，菜单命令中的贴图名带 `.tex`。 其余颜色、偏移、缩放可从原材质沿用。

我参照官方前发在浮点属性里面追加 `_ShadowToonBlend`，值 `0.35`

需要按贴图控制线宽时，再参照官方前发增加 `_OutlineWidthSampler` 和对应灰度图。

## 五、使用新版头发物理

`f044` 已有五条挂在 `Hair_F` 下的摇曳骨链。各链是 `_yure_hair_h_F01a → _yure_hair_h_F01b → hair_F01nub` 这种结构，前两节参与蒙皮，末尾是端点。先用原骨架测试，能看清切换到 Magica Cloth 2 本身带来的变化。

KCES2 1.36.5 的头发 **Full** 档会根据部件版本选择模拟。旧 `f044` 用旧摇曳骨。

刚刚我们设置了 `ver 300` 了，所以开了 Magica Cloth 2。这时就算不改其他的东西，也能自动让物理变得更好一点。

<br>

想让这款发型能单独调参，就在 `GameData/assets/partsmeta.aba` 里取下列文件，复制一份，改名，放进打包目录的 `TextAsset/`，并换成移植版模型的基础名。

| 官方起点 | 放入测试包的文件 | 作用 |
|---|---|---|
| `default_hairf.db2conf` | `hair_f044_90135_kces2.db2conf` | Magica Cloth 2 参数，示例用 `Edge` 碰撞 |
| `default_hairf_col2.dbcol` | `hair_f044_90135_kces2_col.dbcol` | 新版前发碰撞器，包含头、颈、上身等位置的 7 个部件碰撞器 |


- 在编辑器里打开 `.model`，看它里面的 文件名(fileName)，去掉扩展名就是物理文件的基础名。（必须是 model 里面的文件名，外面的不管用哦。也就是 blender 里面的黄色倒三角的名字）
- 头发和挂件游戏会去查找 `基础名.db2conf` 和 `基础名_col.dbcol`，同时还会查旧摇曳骨的 `基础名.dbconf`
- 参数和碰撞器分别查找，分别回退默认文件。 可以只做自定义 `.db2conf`，让碰撞器用游戏默认值。也可以只做 `_col.dbcol`，沿用默认的摆动参数。
- 比如 foobar.model 里面的文件名是 `barfoo.model` 那么基础名就是 `barfoo` ，对应文件 `barfoo.db2conf`、`barfoo_col.dbcol`
- 详情请看[第二课](./第2课--在KCES中使用MagicaCloth2让物体有物理效果.md)

## 调整模型

虽然我们已经用上 magickcloth2 了 但是你会发现效果非常一般，这是因为老模型的网格和骨骼都比较少。

于是我们来改模型，使用 ABA_MOD_EXPLORER，对 公告的 f044_90135_kces2.model 使用转换 glb

转换后得到 f044_90135_kces2.gbl 拖进 Blender

![Blender 导入 glTF 时，“猜测原始绑定姿态”必须取消勾选](image/blender-import-guess-bind-pose.png)

![Blender 导入选项里骨骼方向选“克制（平均）”，取消后自行修改骨骼](image/blender-import-bone-direction.png)

切到透视模式可以看到，骨骼实在是少的可怜

![f044 移植版前发的骨骼链十分稀疏，只有 Hair_F 下每链两根参与蒙皮](image/blender-f044-sparse-bones.png)

作为对比，我们找一个  KCES2 的头发 r235，简直不要太明显

![KCES2 后发 r235 的骨骼链又密又长，数量远多于 f044](image/blender-r235-reference-bones.png)

![r235 的网格细分密集，选中后显示为整片橙色](image/blender-r235-dense-mesh.png)

由于这是一个官方头发，基本的东西已经做好了，否则就要自己处理一下

所以呢，我们直接选中网格点细分，然后选中骨骼多细分几次

![Blender 骨架编辑菜单中的“细分”命令会把所选骨骼打散为小骨骼链](image/blender-armature-subdivide-menu.png)

![细分后的 f044 骨骼链，每根发束都有多段骨骼](image/blender-f044-subdivided-bones.png)

细分好后注意骨骼命名要改一下，详见上一章

![骨骼层级中 _yure_hair_h_F01a 到 F01h 的命名与新增的中间骨](image/blender-bone-hierarchy-rename.png)

然后哪些什么 nub 的 nub 骨可以删掉了，不需要

导出的时候注意设置

![导出 glTF 时勾选“形态键法向”和“形态键切向”](image/blender-export-shape-key-normals.png)

![导出 glTF 时网格要勾选 UV、法向和切向](image/blender-export-uv-normals-tangents.png)

然后用 gltf2model 命令或者 ABA_EXPLORER 转换回去

### 穿头、穿脸要改哪个文件

游戏优先读模型同名的 `基础名_col.dbcol`，找不到才按槽位找默认文件。

原来的 `f044` 按原菜单的版本，在缺少专用碰撞器文件时会找 `old_default_hairf_col.dbcol`。

而我们改了版本以后，在缺少专用碰撞器文件时会查找  `default_hairf_col2.dbcol`

`old_default_hairf_col.dbcol` 有 6 个部件碰撞器，新的 `default_hairf_col2.dbcol` 有 7 个，多了一只挂在 `Bip01 Spine1a` 的胶囊。

| 绑定骨骼 | 个数 | 用途 |
|---|---:|---|
| `Bip01 Head` | 3 | 头部和刘海周围的胶囊，穿头或前发离脸太远时从这一组查起 |
| `Bip01 Neck`、`Bip01 Spine1a` | 各 1 | 颈和上身的胶囊，主要检查鬓角和较长的发束 |
| `Mune_L`、`Mune_R` | 各 1 | 随体型变化的上身胶囊 |

**`_col.dbcol` 管碰撞器的位置和尺寸，`.db2conf` 管求解时的碰撞模式、摩擦和发骨粒子半径。** 

KCES2 从 `.dbcol` 转换普通胶囊、球和随体型变化的胶囊，同时挂上游戏内置的肢体和地面碰撞器。

头发的转换分支会略过平面碰撞器。随体型碰撞、肢体开关等细节见 [第二课](./第2课--在KCES中使用MagicaCloth2让物体有物理效果.md)。

<br>

- **碰撞器位置对，边缘还会穿**，先只加大负责那一块的胶囊半径。例子可以把第一只胶囊的两个半径从 `0.050` 暂时调到 `0.053`，看同一段动作里接触范围有没有变化。这个数值是对照用的试调量。刘海被顶得太远时反向微调。
- **保护范围偏到另一边**，改 `localPosition` 或 `center`。前者是以绑定骨骼为基准的碰撞器位置，后者是碰撞器自身坐标下的中心偏移。胶囊沿 `direction` 指定的本地轴伸展，`height` 是轴向段的长度，两端半径另外计入轮廓。
- **Stop 档也有重叠**，先检查原网格、权重和头型适配。只有运动时穿模就回到 Full 档，分辨是碰撞器覆盖不足，还是发片伸出模拟骨链太远。
- **前发和后发互相穿**，要看发片之间的碰撞。这套配置有头身碰撞，`selfCollisionConstraint.selfMode` 和 `syncMode` 都是 `0`，前后发采用各自的模拟。先检查两件发型的静态重叠和运动范围。

报错这种说明哪里名字填错了，没加载到对应的物品

```
[Error  : Unity Log] NullReferenceException: Object reference not set to an instance of an object
Stack trace:
(wrapper dynamic-method) TBodySkin.DMD<TBodySkin::Load>(TBodySkin,MPN,PropBase,UnityEngine.Transform,UnityEngine.Transform,System.Collections.Generic.Dictionary`2<string, TBody/BoneShare>,string,string,TBody/SlotID,string,int,string,int,bool,int,TBodySkin/SplitParam,Parts.Menu/TargetBodyType,int)
TBody.AddItem (MPN mpn, System.Int32 subno, TBody+SlotID slotId, PropBase prop, System.String filename, System.String AttachSlot, System.String AttachName, System.Boolean f_bTemp, System.Int32 version, MPN parentMPN, TBodySkin+SplitParam splitParam, Parts.Menu+TargetBodyType targetBodyType, System.Int32 skirt_phys_ver) (at <18681162336f43eabef32c4ab888a849>:0)
PartsMenuManager.Exec (Parts.Menu menu, Maid maid, System.Boolean temp, PropBase propBase, MPN parentMPN, Parts.Menu+DEFINE defines) (at <18681162336f43eabef32c4ab888a849>:0)
PartsMenuManager.Exec (System.String menuFile, Maid maid, System.Boolean temp, PropBase prop, MPN parentMPN, Parts.Menu+DEFINE defines) (at <18681162336f43eabef32c4ab888a849>:0)
(wrapper dynamic-method) Maid.DMD<Maid::ProcItem>(Maid,MaidProp)
(wrapper dynamic-method) Maid.DMD<Maid::AllProcPropSeq>(Maid)
(wrapper dynamic-method) Maid.DMD<Maid::Update>(Maid)
```

### 碰撞合适以后再调整摆动

如果碰撞改善了，但转头时刘海还是一整片折弯，下一步才是改网格蒙皮。把原 `.model` 连同它引用的 `.mmesh` 放在同一目录，再对 `.model` 运行 `convert2gltf`。

用 ABA EXPLORER 的解包产物选项打开工作的文件夹，对 `hair_f044_90135_kces2.model` 使用 转换为 glTF，得到 glb，可以在 Blender 中打开。

（转换为 glTF 时请对 .model 文件执行转换，它会一并处理所引用的 .mmesh；直接转换独立的 .mmesh 得到的文件不完整，缺少骨架、蒙皮权重、变形目标与材质名）

导入 Blender 时有一些选项需要注意，请看这里 [模型转换命令说明](https://github.com/MeidoPromotionAssociation/MeidoSerialization/blob/main/docs/cli-document.md#kces-modelmeshanimationclip-%E4%B8%8E-audioclip)

<br>

在 Blender 保留原有的五个 `F01a` 至 `F05a` 链根和它们共同的父节点 `Hair_F`，沿发束曲线增加中间骨骼，并把原来压在两根骨上的权重平滑分给新节点。可继续保留 UV，直接用本课做好的贴图。导回时用 `gltf2model` 生成一对新 `.model` 和 `.mmesh`，检查模型里的材质引用仍指向新材质。 


## 六、打包和进游戏检查

把文件按类别放置，解包的时候在哪个子文件夹就放到哪个子文件夹，原则上不能乱放，否则不能打包

然后在 ABA EXPLORER 中使用打包命令。

## 最后检查

把 `.aba` 和 `.ct` 一起放进 `GameData/dlc` 或者 `GameData/assets` （只能放这两个文件夹，不能放子文件夹，等我整个插件吧），重启 KCES2，选择「ラウンドカジュアル　前髪（KCES2）」。可以搭配新版后发 `crc2_hair_r236_i_.menu`「シュガーロング」，用同一个角色和灯光对照原版。

| 想确认的现象 | 在游戏里怎么检查 |
|---|---|
| 前发是否按 KCES2 分类 | 检查新条目是否还带 K1，再确认内部文件名和 `partsVer.item2` |
| 整头发色是否联动 | 重新选一次 KCES2 发色预设，分别改 `基本`、`1影` 和 `ハイライト`，看前后发是否都响应 |
| 同一预设下前发还是偏暗 | 先降低前发 `_s1`、`_s2` 的 Alpha，逐层调。前发发灰或反光过硬，再调 `_hiref`、`_skinref` 的覆盖 |
| 分区颜色涂错位置 | 在编辑器只给一束换显眼的颜色，再核对 UV0、对应灰度和 `房tex` 中的范围 |
| 碰撞或摆幅异常 | 在 **Full** 档做转头、低头和恢复动作。确认目录里有当前模型同名的碰撞器，再按本课第五节检查碰撞体覆盖和蒙皮 |

KCES2 发色界面会根据已装备的头发类型裁剪预设层，检查联动时请用新版前发，并换一份新版预设。若你搭配的是原配旧后发 `hair_r044`，它只会使用自己菜单里声明的旧调色层，仍可用同样的办法单独移植。

## 成品

![KCES2 编辑器中装上移植前发后的整体效果，左侧可见新前发条目与颜色变体](image/kces2-editor-front-hair-preview.png)

![KCES2 编辑器“毛房设置”与颜色变体界面，可单独调每束头发的颜色](image/kces2-editor-hair-bundle-color-panel.png)

![成品发型换上深色发色后的斜侧面效果](image/f044-kces2-final-result.png)

# 从 COM3D2 文件移植到 KCES2

此为概述，下节课再移植衣服作为案例。



前面的 `f044` 是从官方的 KCES 的版本开始改的。

恰巧这个头发在 CM3D2 里面也有，在 CM3D2 文件夹用 SybarisArcEditor 搜索 `f044` 即可找到。

`r144` 这个头发也有 COM3D2 版本，这款头发 COM3D2 KCES1 KCES2 版本全部集齐了，是很好的学习材料。

`KCES2/GameData/dlc/parts_bv001.aba` 和 `KCES2/GameData/dlc/parts_bv001_2.aba` 内的 `crc2_hair_r236_i_.menu` 是 `r144` 的 KCES2 版本

`KCES2/GameData/dlc/parts_personal_om005.aba` 内的 `hair_r144_i_.menu` 是 `r144` 的 KCES1 版本，非常建议用来学习对照。

<br>

如果手里拿到的是 COM3D2 的 `.menu`、`.mate`、`.model` 和 `.tex`，就先把模型和贴图换成 KCES 能读的格式，再重建菜单和材质。

### 1. 先看手里有什么

| | `hair_f044`「ラウンドカジュアル　前髪」 | `hair_r144`「シュガーロング」 |
|---|---|---|
| 部位 | 前发，`hairf`，装备槽 `hairF` | 后发，`hairr`，装备槽 `hairR` |
| `.menu` 里可照搬的内容 | 四条饰品挂点，没有长度命令。想加长度调节，可在确认骨根名字一致后参考本课前面的 KCES 版 `f044` | 一条后发 `length` 命令，匹配 `_yure_hair_h_R*` |
| COM3D2 `.model` | 5,118 顶点、8,044 三角面、11 个蒙皮绑定骨 | 16,331 顶点、24,164 三角面、41 个蒙皮绑定骨 |
| 原素材贴图目录 | `hairf044/` | `texture/` |
| 额外文件 | `hair_f044-hairf.pmat`，记录旧材质的渲染队列 `980` | 这份素材只带菜单、材质、模型和贴图 |

两份素材都有 `_mugen.tex`、`_mugen_shadow.tex`、`_mugen_s.tex`、`_i_.tex`。

目录里还有按颜色预先画好的 `_black`、`_brown`、`_yellow` 等套图。先用 `_mugen` 这套无限色中性色素材做主体。

本例的两份 COM3D2 资源里没有 `_grada.tex`、`.phy` 或 `.col`。可以用 MeidoSerialization 的 `convert2json` 打开旧菜单和材质，核对 `additem`、挂点、颜色和引用文件名。

### 2. 把一体的 COM3D2 模型拆成 KCES 的模型和网格

COM3D2 的 `.model` 包含网格、骨骼、蒙皮和材质。

KCES 把网格单独存成 Unity Mesh（`.mmesh`）和 `.model` 其 `.model` 存骨骼层级、网格引用和材质名。虽两种文件都叫 `.model`，但是内容是不一样的。

1. 在 Blender 用 **CM3D2 Converter** 插件导入旧 `.model`。导入操作见 [COM3D2 第 2 课](../90135的COM3D2简明MOD教程/第2课--初次修改模型之简易修改袜子穿模.md)。
2. 然后把模型导出为 **GLB** 格式，记得查看 [模型转换和 Blender 导出说明](https://github.com/MeidoPromotionAssociation/MeidoSerialization/blob/main/docs/cli-document.md#kces-modelmeshanimationclip-%E4%B8%8E-audioclip)，每个 GLB 保留本款的一个网格节点和对应骨架。导出时保留 UV、法线、蒙皮，还要保留骨链的父节点和端点。沿用 UV0 的排布和骨骼名称，后面的旧贴图、长度命令和摇曳骨规则都依赖它们。第一轮可以先保留原权重和比例，确认能装备以后再加骨。
3. 从刚刚导出 GLB 生成 KCES `.model` 和 `.mmesh`。用 MeidoSerialization 的 `convert2gltf` 命令或者用 ABA EXPLPRER  对 `.glb` 使用，生成 `.model` 和 `.mmesh`。

~~~powershell
.\MeidoSerialization.exe gltf2model .\hair_f044_90135_from_com3d2.glb -o .\converted
.\MeidoSerialization.exe gltf2model .\hair_r144_90135_from_com3d2.glb -o .\converted
~~~

把生成的 `.model` 放进 `TextAsset/`，`.mmesh` 放进 `Mesh/`。

GLB 的材质槽按子网格顺序对应，材质参数和贴图由下一步的 `.materialassets` 提供。

记得查看 [模型转换和 Blender 导出说明](https://github.com/MeidoPromotionAssociation/MeidoSerialization/blob/main/docs/cli-document.md#kces-modelmeshanimationclip-%E4%B8%8E-audioclip)

<br>

**用已转换的同款模型对照。** `parts_dlc068.aba` 里有 KCES 版 `f044`，`parts_personal_om005.aba` 里有 KCES 版 `r144`。

可以对照这两份素材与官方 KCES 旧版的骨骼层级、蒙皮骨名称和顶点位置与 UV0 的配对。

两款都能对应，`r144` 的顶点顺序有所改变，并且 KCES 网格还有第二套 UV。

官方重制的 `crc2_hair_r236` 可参考调色命令，它的贴图按重制网格的 UV 排布制作。


当然 KCES 的素体调整过，可能出现对不准的情况。

KCES2 的专用 Blender 插件还未出现，从零创建过于困难。

建议使用 mesh 移植方式，找一个相似的 KCES 官方头发，借用其骨骼，然后微调位置和骨骼。

移植衣服时我再详细描述

### 3. 转换旧 TEX，再做 KCES 材质

对旧 `.tex` 先用 `convert2image` 得到 PNG。

把 PNG 按新部件名命名，再用 `convert2texture2d` 生成 KCES 原生 Texture2D，放到 `Texture2D/`。这样打包时会登记新的 TEX 名字，材质里也能用它。

先用官方 KCES 同款的前发或后发材质作模板，复制条目到自己的 `.materialassets`。

这两份 COM3D2 的 shader 都是 `CM3D2/Toony_Lighted_Hair_Outline`，官方 KCES 同款用的是 `CM3D2/Toony_Lighted_Hair_Outline_Tex`。

先用官方 KCES 这套 shader 和默认属性，再把纹理属性换成刚转换的素材。

目前看来所有KCES 物品都是无限色的，所以要制作无限色纹理（贴图）

| KCES 纹理属性 | 从哪里取 |
|---|---|
| `_MainTex`（0）、`_OutlineTex`（9） | 改成带 `_mugen` 的纹理 |
| `_ShadowTex`（3） | 改成带 `_mugen_shadow` 的纹理，接上第三节的独立阴影层后设为 `null` |
| `_HiTex`（8） | 改成带 `_mugen_s` 的纹理 |
| `_ShadowRateToon`（4）、`_OutlineToonRamp`（10） | 沿用模板里的游戏共用资源 `toondressa_shadow` |

容器内的材质名用 `hair_f044_90135_from_com3d2-hairf.mate` 和 `hair_r144_90135_from_com3d2-hairr.mate`，要和模型中的无后缀引用对应。

KCES 材质的纹理名也填无 `.tex` 后缀的名字。


### 4. 重建菜单，先试能不能装备

用 KCES MOD EDITOR 复制一个同部位的 KCES 菜单到自己的 `.menuassets`。可把两个新条目都放进 `parts_hair_90135_from_com3d2.menuassets`。原 COM3D2 菜单用于查物品名、说明、挂点和长度。

- 新条目分别取名 `hair_f044_90135_from_com3d2_i_.menu`、`hair_r144_90135_from_com3d2_i_.menu`，类别分别为 `hairf`、`hairr`
- 菜单用 KCES2 布局（`version = 1005`、`indexedArrayWidth = 32`），`partsVer.item2` 写 `300`，命令列表先写 `ver 300`，再写 `additem` 指向新模型，前发用 `hairF`，后发用 `hairR`
- 在 `additem` 之后，给前发复制旧菜单的四条 `アタッチポイントの設定`，给后发复制旧菜单的 `length`。本例沿用新版头发模板的 `colorSetText = null_mpn`。原 COM3D2 的 `color_set haircolor _I_haircolor_*.menu` 负责找颜色差分，发色联动等下一步接第三节的命令
- `iconFileName` 填新图标的无后缀名，例如 `hair_f044_90135_from_com3d2_i_`。KCES2 先找同名 Sprite，之后也能用 `Texture2D/` 里转换好的同名 `_i_.tex` 生成图标

第一轮的打包目录可以按下面放。示例把前发和后发放进同一对 ABA 和 CT。打包基础名用 `parts_hair_90135_from_com3d2`，和两个容器的名字保持一致。

~~~text
准备打包的目录/
├─ TextAsset/
│  ├─ parts_hair_90135_from_com3d2.menuassets
│  ├─ parts_hair_90135_from_com3d2.materialassets
│  ├─ hair_f044_90135_from_com3d2.model
│  └─ hair_r144_90135_from_com3d2.model
├─ Mesh/
│  ├─ hair_f044_90135_from_com3d2.mmesh
│  └─ hair_r144_90135_from_com3d2.mmesh
└─ Texture2D/
   └─ 两款各四张 TEX（mugen、mugen_shadow、mugen_s、i_）
~~~

按第六节打包，把 `.aba` 和 `.ct` 一起试装。第一轮只保留这些命令，确认两件头发都能进正确列表、能装备、头型和方向正确、贴图对齐。逐项调通之后，继续下面两步。

### 5. 再加跟随预设的调色

把第一轮用的旧 `_mugen`、`_mugen_shadow` 和 `_mugen_s` 当绘图素材，按本课第三节做 `_base`、`_line`、两层阴影、反光和高光。菜单也沿用官方模板的发色声明，`defineTagNames = 10`（`COLOR_MUGEN` 与 `COLOR_GRADA`），`defineFirst = 2`。前发可以照本课 `f044` 的命令，后发把目标换成 `hairr`，发色来源仍写 `LinkColor=hairf,...` 或 `LinkColorAlpha=hairf,...`。需要后发内侧反光时，可参考 `r236` 的 `裏照り返し`。分区蒙版要按当前网格的 UV0 画，最后再加 `房tex`。

旧素材没有渐变位置图时，有两条起步方式。

- 对这两款同名练习，可以用官方 KCES **旧版同款**的 `hair_f044_grada.tex`、`hair_r144_grada.tex`。同款的 UV0 已对照过。导出为 PNG，用自己的前缀生成新 TEX，再把 `gradacolordef` 的第三个参数指过去
- 给没有对应 KCES 版的头发试做时，`gradacolordef` 的第三个参数也可用 UV 上的线段，例如 `0.0:0.0~0.0:1.0`。这是沿同一张 UV 图指定的渐变方向。先用统一发色检查联动，多块 UV 岛各自需要从根到梢渐变时，再给该发型制作专用 `_grada`

### 6. 按前发和后发各自启用物理

保留前面第一轮导入的摇曳骨链，`partsVer.item2` 和 `ver` 都写 `300`，先在 **Full** 档用游戏默认值做对照。要单独调时，按各款新 `.model` **内部的 `fileName`** 去掉扩展名后命名。

| 部件 | 参数底稿和新文件 | 碰撞器底稿和新文件 |
|---|---|---|
| `f044` 前发 | `default_hairf.db2conf` → `hair_f044_90135_from_com3d2.db2conf` | `default_hairf_col2.dbcol` → `hair_f044_90135_from_com3d2_col.dbcol` |
| `r144` 后发 | `default_hairr.db2conf` → `hair_r144_90135_from_com3d2.db2conf` | `default_hairr_col2.dbcol` → `hair_r144_90135_from_com3d2_col.dbcol` |

这一轮的四份默认底稿可从 `partsmeta.aba` 取。如果移植的其他 COM3D2 发型另外带了 `.phy` 或 `.col`，它们可以用来查原来的物理表现和碰撞形状。摆动参数、胶囊大小、挂在哪根骨头上要按 KCES 的格式重新设。回看第二课的参数和碰撞器说明，改完再打包测试。 [第 2 课　Magica Cloth 2 配置和读取流程](./第2课--在KCES中使用MagicaCloth2让物体有物理效果.md)
