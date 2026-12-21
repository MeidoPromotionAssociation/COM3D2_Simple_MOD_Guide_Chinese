在 COM3D2 中 .asset_bg 本质上是使用 Unity 5.6.4f1 打包生成的标准 Unity AssetBundle 文件，然后手动修改后缀名并配合插件加载。

一般作为背景或者是场景道具使用，好处就是你在 Unity 里面做成什么样，在 COM3D2 里面基本就是什么样的（2.5 支持更佳，2 有些东西会不太一样），似乎占用也要低一些

Unity 能够向下兼容自己版本以及更低版本的 AssetBundle，所以 COM3D2.5 能够用 Unity 2022.3.62f2 以及更低版本打包的 .asset_bg，而 COM3D2 就只能使用 Unity 5.6.4f1 打包

使用方法什么的参考 [如何玩场景MOD - ShaderServant 如何玩场景](https://github.com/90135/COM3D2_GUIDE_CHINESE/blob/main/%E5%A6%82%E4%BD%95%E7%8E%A9%E5%9C%BA%E6%99%AFMOD%20-%20ShaderServant%20%E5%A6%82%E4%BD%95%E7%8E%A9%E5%9C%BA%E6%99%AF.md)

<br>

以下是简易的制作与打包步骤：

## 1.准备 Unity 环境

1. 下载对应版本： 必须使用与 COM3D2 游戏本体引擎完全一致的 Unity 5.6.4 或 COM3D2.5 对应的 Unity 2022.3.62f2。 使用更高或更低版本的 Unity 打包可能会导致游戏无法读取或贴图/着色器报错。
2. 新建项目： 创建一个新的 3D 项目，将你的 3D 场景模型、贴图、材质球（Shader）甚至动画/粒子特效导入到 Assets 文件夹中。


## 2.制作 Prefab（预制体）

1. 将模型拖入场景（Hierarchy 面板）中，调整好位置（Position 归零）、旋转和缩放比例（注意 Unity 默认单位是米，确认与游戏内人物比例协调，我不记得了，你自己试一下）。
2. 为模型配置好所需的材质（Material）和着色器（Shader）。
3. 关键命名规范： 将调整好的整个场景或道具根节点从 Hierarchy 拖回 Assets 文件夹生成 Prefab。
	- 注意： 如果你想让该文件在拍照模式中直接被自动识别（无需额外写 .nei 列表），请确保 Prefab 的名称与最终打包的 AssetBundle 名称保持完全一致。

## 3.设置 AssetBundle 标签
1. 在 Assets 面板中点击选中你刚刚制作好的 Prefab。
2. 查看右侧 Inspector 面板的最底部，找到 AssetBundle 选项。
3. 点击第一个下拉菜单，选择 New...，输入你的自定义包名（可以用中文，不要包含大写字母或特殊符号，Unity 会自动转为小写）。第二个下拉菜单（Variant）留空即可。

## 4.使用打包脚本打包


Unity 5.6 默认没有自带导出 AssetBundle 的菜单按钮，需要添加一个简单的编辑器脚本：

1. 在 Assets 文件夹下新建一个名为 Editor 的文件夹（名称必须严格为 Editor）。
2. 在 Editor 文件夹内新建一个 C# 脚本，命名为 BuildAssetBundles.cs，双击打开并替换为以下代码
3. 保存脚本回到 Unity，等待右下角编译完成后，点击顶部菜单栏的 Assets -> Build AssetBundles。
4. 打包完成后，打开项目根目录下的 Assets/AssetBundles 文件夹，你会看到几个新生成的文件。找到那个没有后缀名且与你包名相同的文件（例如 my_custom_stage，不要选 .manifest 文件）。

切勿直接框选整个文件夹打包！

脚本中使用了 SelectionMode.DeepAssets（深度遍历选中的所有子资源）。
- 错误操作： 如果你直接选中包含模型、贴图、材质的整个文件夹，再点 Build Bundle，脚本会给文件夹里的每一张贴图、每一个材质都单独设置一个 AssetBundle 名字并拆分成几十个独立的小文件！
- 正确操作： 每次打包时，只用鼠标左键单独选中那个制作好的 .prefab 预制体文件（按住 Ctrl 可多选几个不同的 Prefab），然后再点击 Assets -> Build Bundle。Unity 会自动把该 Prefab 依赖的贴图和材质一起打进这单个文件里。

(你不需要在 Inspector 底部手动设置 AssetBundle 名字。只需在 Assets 窗口中选中你要导出的 Prefab，点击 Assets -> Build Bundle，它会自动把文件名转为小写并设为包名，打包到 Assets/Bundles 目录。)

(顶部菜单栏还多了 Tools -> Clear All AssetBundle Names（一键清除所有包的标签，防止下次打包把旧文件一起重复打包）和 Check All AssetBundle Names（在 Console 控制台打印当前所有被标记的资源））

```csharp
using UnityEditor;
using UnityEngine;
using System.IO;

public class CreateAssetBundles
{
    [MenuItem("Assets/Build Bundle")]
    static void BuildAllAssetBundles()
    {
        string assetBundleDirectory = "Assets/Bundles";
        if (!Directory.Exists(assetBundleDirectory))
        {
            Directory.CreateDirectory(assetBundleDirectory);
        }
        Object[] selectedAssets = Selection.GetFiltered(typeof(Object), SelectionMode.DeepAssets);
        foreach (Object obj in selectedAssets)
        {
            string path = AssetDatabase.GetAssetPath(obj);
            if (Directory.Exists(path) || path.EndsWith(".cs"))
            {
                continue;
            }
            AssetImporter importer = AssetImporter.GetAtPath(path);
            if (importer != null)
            {
                string bundleName = Path.GetFileNameWithoutExtension(path).ToLower();
                importer.assetBundleName = bundleName;
                Debug.Log("Export: " + path + " -> " + bundleName);
            }
        }
        AssetDatabase.RemoveUnusedAssetBundleNames();
        BuildPipeline.BuildAssetBundles(assetBundleDirectory, BuildAssetBundleOptions.None, BuildTarget.StandaloneWindows64);
    }

    [MenuItem("Tools/Clear All AssetBundle Names")]
    static void ClearABNames()
    {
        foreach (string name in AssetDatabase.GetAllAssetBundleNames())
            AssetDatabase.RemoveAssetBundleName(name, true);
        Debug.Log("Cleanup complete");
    }

    [MenuItem("Tools/Check All AssetBundle Names")]
    public static void CheckAssetBundleNames()
    {
        string[] assetPaths = AssetDatabase.GetAllAssetPaths();

        foreach (string path in assetPaths)
        {
            AssetImporter importer = AssetImporter.GetAtPath(path);
            if (importer != null && !string.IsNullOrEmpty(importer.assetBundleName))
            {
                Debug.Log("Asset: " + path + " -> Bundle: " + importer.assetBundleName);
            }
        }
    }
}
```



## 5. 重命名与游戏内测试

1. 将该无后缀文件重命名，加上 .asset_bg 后缀（例如 my_custom_stage.asset_bg）。
2. 将文件放入游戏目录的对应文件夹中（需确保已安装 [COM3D2.MaidLoader](https://github.com/Pain-Brioche/COM3D2.MaidLoader)）：
	- 作为背景/舞台加载： 放入 COM3D2\Mod\PhotoBG_NEI\
	- 作为可移动道具加载： 放入 COM3D2\Mod\PhotoBG_OBJ_NEI\
	- 详细参考 [如何玩场景MOD - ShaderServant 如何玩场景](https://github.com/90135/COM3D2_GUIDE_CHINESE/blob/main/%E5%A6%82%E4%BD%95%E7%8E%A9%E5%9C%BA%E6%99%AFMOD%20-%20ShaderServant%20%E5%A6%82%E4%BD%95%E7%8E%A9%E5%9C%BA%E6%99%AF.md)
4. 启动游戏进入拍照模式，即可在背景或道具里面的 AutoBG 还是啥类别里面，找到你的自定义模型。

注：若你需要自定义拍照模式菜单里显示名称、缩略图图标，或将多个 Prefab 打包进同一个 .asset_bg 中，则需要额外编写对应的 .nei 配置文件，但是我没研究过

