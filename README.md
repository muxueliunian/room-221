# 221 宿舍 3D 参观

按照片还原的宿舍，网页里可以第一人称走进去看：两排上下铺和书桌、大门通道（六个柜子、鞋架）、厕所、阳台，还有上铺电脑桌的视角和俯视总览。

## 在 Windows 11 上运行

需要 [Node.js](https://nodejs.org/) 20 以上。在项目目录打开 PowerShell：

```powershell
npm install
npm run dev
```

浏览器打开终端里显示的地址即可。`npm run build` 生成 `dist/`，是纯静态文件，可以放到任何静态托管。

| 设备 | 走动 | 转头 | 其他 |
| --- | --- | --- | --- |
| 电脑 | W A S D 或方向键，Shift 加速 | 按住鼠标拖动；双击画面锁定鼠标 | Q / E 转身，Esc 退出锁定 |
| 手机 | 左下角摇杆 | 在画面右边滑动 | 俯视总览里双指缩放 |

## 改尺寸

所有尺寸都在 `modeling/dimensions.json`，单位是米，每一组都写了来源：`user` 是本人给的，`photo` 是从照片推算的，`guess` 是照片里看不到、按常见做法估计的。量到真实尺寸后改这个文件，再重新生成模型。

| 项目 | 现在的值 | 来源 |
| --- | --- | --- |
| 床长 | 2.00 | 本人 |
| 床宽 | 0.90 | 照片。本人记得是 1.2，但三张照片各自推算都在 0.88 到 0.94 之间 |
| 两排床之间的过道 | 1.52 | 照片 |
| 主房间长 / 高 | 4.85 / 2.95 | 照片 |
| 大门 | 0.855 x 1.95 | 照片 |
| 地砖 | 0.60 | 照片，用作比例尺 |
| 花洒高度 | 2.05 | 估计 |

## 在自己电脑上用显卡出图和烘焙

不用装 Blender，脚本用的是 Python 版的 Blender（`bpy` 5.3.1）。它只认 **Python 3.13（64 位）**，别的版本装不上。

第一次使用先准备环境（`modeling\.venv` 已经有了就跳过）。到 [python.org](https://www.python.org/downloads/) 装 3.13，在项目目录打开 PowerShell。如果提示 `py` 找不到 3.13，把 `py -3.13` 换成 3.13 的 `python.exe` 完整路径：

```powershell
py -3.13 -m venv modeling\.venv
modeling\.venv\Scripts\python -m pip install -r modeling\requirements.txt
```

**出静态图**，存到 `renders\`：

```powershell
modeling\.venv\Scripts\python modeling\render.py
```

**给网页烘焙**光照和模型，一条命令做完搭建、烘焙、压缩、检查：

```powershell
npm run bake -- --size 4096 --samples 256
```

- 任何一步出错都会停下并说明原因，`public\models\` 保持原样；全部检查通过才会整体替换。中间结果在 `modeling\.work\`，不进仓库。
- 显存不够（报 `Out of memory`）就改成 `--size 2048 --samples 256`。
- 完成后用 `npm run dev` 看效果，满意再提交 `public\models\` 整个文件夹。里面只有生成的模型和贴图。

其他说明：

- 启动时会打印用的是哪块显卡，例如 `渲染设备：OPTIX，NVIDIA GeForce ...`。顺序是 OptiX、CUDA、HIP（A 卡），都没有就用处理器。想强制用处理器，先运行 `$env:ROOM221_DEVICE = "CPU"`。显卡驱动请更新到较新的版本。
- 只渲染一个机位、换大小或采样数：`modeling\.venv\Scripts\python modeling\render.py room --long 3840 --samples 512`。机位名在 `modeling\views.json`，`room-now` 和最近一张实拍（晚上、收拾到一半）同一个角度，主房间的床铺、桌面和地上物件都按它摆。加 `--crop 0,.6,1,1` 只渲染一块（左,上,右,下）。
- 阳光照进来、能看见光束的版本：再加 `--mood sun`。照片里没有这种光，是另做的氛围。
- 只换机位、没改模型时加 `--reuse` 可以跳过搭建。
- 被子、衣服、窗帘是布料模拟的，结果缓存在 `modeling\cache\`，参数不变就直接用。
- 单看一件素材：`studio.py chair`；同类素材合影：`gallery.py shoes`，都用 `modeling\.venv\Scripts\python` 运行。

### 可选：扫描贴图

```powershell
modeling\.venv\Scripts\python modeling\fetch_textures.py
```

从 [ambientCG](https://ambientcg.com) 下载 4 张 CC0 贴图（布纹、墙面、喷漆金属、手印）到 `modeling\.textures\`，来源和许可记在同目录的 `SOURCES.md`。下载过以后，出图和烘焙会自动用上，烘焙时来源说明会一起放进 `public\models\SOURCES.md`。没下载就用程序生成的，不影响使用。

觉得纹理太粗、太明显，改 `modeling\scan_textures.json`：`size` 是平铺一遍的米数，`strength` 是强度，`enabled` 改成 `false` 就停用这一张。改完不用重新下载。

## 目录

```
modeling/dimensions.json   所有尺寸
modeling/assets/           每件素材的造型：软物、鞋、椅子、电脑、床架、门窗、卫浴、杂物
modeling/lib/              房间、摆放、材质、贴图、灯光、烘焙
public/models/             生成好的模型和光照贴图
src/                       网页（Three.js + TypeScript，没有用框架）
```

门、柜门、灯、风扇、椅子、窗帘、毛巾等都是单独命名的物体，原点就在转轴上，`userData` 里有 `kind`、`label` 和开门角度，以后加交互直接用。

## 素材来源

模型和贴图由 `modeling/` 里的脚本生成，只有一处第三方素材：外卖碗上的国潮祥云纹，来自 [carm-outsource/LIANYUN](https://github.com/carm-outsource/LIANYUN)（MIT，有改动），说明和许可全文见 `modeling/third_party/`，网页里附在 `third-party.txt`。如果用了可选的扫描贴图，处理过的小图会进入 `public/models/detail/`，来源见 `public/models/SOURCES.md`（ambientCG，CC0 1.0）。照片里的品牌标志、聊天内容、门上告示的文字、动漫图案和玩偶角色都换成了中性的替代图案。原始照片不在这个仓库里。
