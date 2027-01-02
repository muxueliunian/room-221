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
| 电脑 | W A S D 或方向键，Shift 加速，C 蹲下 | 按住鼠标拖动；双击空白处锁定鼠标 | Q / E 转身，Esc 退出锁定 |
| 手机 | 左下角摇杆 | 在画面右边滑动 | 俯视总览里双指缩放 |

能动手的东西，鼠标指上去会写出能做什么：

- **开关**：阳台门边是日光灯，鞋架上方是通道灯，厕所门边是厕所灯；通道口墙上两个旋钮管两台风扇。点一下就行，右上角“灯光和时间”里也能开关，还能把时间拖到白天、傍晚、夜里。
- **门和柜门、屏幕**：点一下打开或关上。
- **椅子、箱子、鞋、瓶子、枕头**：按住拖，轻的能拿起来扔，重的只能在地上拖；走过去也会把它们推开。滚轮调远近。手机上按住停一下再拖。
- **毛巾和阳台窗帘**：按住拉，毛巾用力能扯下来，窗帘能沿杆子拉开，风扇开着会飘。
- “东西放回原处”把它们全部复位。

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
npm run bake -- --size 4096 --samples 128
```

- 任何一步出错都会停下并说明原因，`public\models\` 保持原样；全部检查通过才会整体替换。中间结果在 `modeling\.work\`，不进仓库。
- 灯和日光分开烘，一共 26 步，窗口里会显示做到第几步、大约还要多久。中途关机、报错或按了 Ctrl+C 都没关系，用同样的参数再运行一次，会从没做完的那一步接着烘。改过 `modeling\` 里的代码就会从头来。
- 显存不够（报 `Out of memory`）就改成 `--size 2048 --samples 128`。
- 完成后用 `npm run dev` 看效果，满意再提交 `public\models\` 整个文件夹。里面只有生成的模型和贴图。

其他说明：

- 启动时会打印用的是哪块显卡，例如 `渲染设备：OPTIX，NVIDIA GeForce ...`。顺序是 OptiX、CUDA、HIP（A 卡），都没有就用处理器。想强制用处理器，先运行 `$env:ROOM221_DEVICE = "CPU"`。显卡驱动请更新到较新的版本。
- 只渲染一个机位、换大小或采样数：`modeling\.venv\Scripts\python modeling\render.py room --long 3840 --samples 512`。机位名在 `modeling\views.json`，`room-now` 和最近一张实拍（晚上、收拾到一半）同一个角度，主房间的床铺、桌面和地上物件都按它摆。加 `--crop 0,.6,1,1` 只渲染一块（左,上,右,下）。
- 阳光照进来、能看见光束的版本：再加 `--mood sun`。照片里没有这种光，是另做的氛围。
- 只换机位、没改模型时加 `--reuse` 可以跳过搭建。
- 被子、衣服、窗帘是布料模拟的，结果缓存在 `modeling\cache\`，参数不变就直接用。
- 单看一件素材：`studio.py chair`；同类素材合影：`gallery.py shoes`，都用 `modeling\.venv\Scripts\python` 运行。

### 表面纹理

所有纹理都由 `modeling/lib/surfaces.py` 算出来，没有用扫描素材，也不需要下载。每种材质叠两层：一张大图（0.2 到 2.2 米，木纹走向、釉面起伏、擦痕）和一张细图（2 到 8 厘米，导管孔、纱线、毛圈、喷塑颗粒），各有起伏、粗糙度和明暗，凑近到 30 厘米看也不糊。哪种材质用哪两张、多强，在 `modeling/lib/materials.py` 的 `SURF` 里改。

### 光照是怎么分层的

天光、下午的太阳、两根日光灯、通道灯、厕所灯、屏幕各烘一份（直接照到的光按原尺寸，反弹的光用一半尺寸、两倍采样再抹匀），网页按开关和时间加起来，所以关灯、天黑都是算出来的光，不是调暗画面。会动的东西不进这些贴图，只记自己的遮挡，另外在空间里每隔 24 厘米取一个点记下六个方向的光（`probes.bin`），椅子推到哪里就用哪里的光。

只改了模型外观或贴图、没动光照时，加 `--skip-light` 可以沿用上一次的烘焙：`npm run bake -- --size 4096 --skip-light`。

## 目录

```
modeling/dimensions.json   所有尺寸
modeling/assets/           每件素材的造型：软物、鞋、椅子、电脑、床架、门窗、卫浴、杂物
modeling/lib/              房间、摆放、材质、贴图、灯光、烘焙
public/models/             生成好的模型和光照贴图
src/                       网页（Three.js + TypeScript，没有用框架）：light 合成光照，surface 表面着色，physics 刚体，cloth 布料，interact 点和拖
```

门、柜门、灯、风扇、椅子、窗帘、毛巾等都是单独命名的物体，原点就在转轴上，`userData` 里有 `kind`、`label` 和开门角度。哪些能推、多重、用什么形状碰撞，在 `modeling/lib/parts.py`。

## 素材来源

模型和贴图由 `modeling/` 里的脚本生成，只有一处第三方素材：外卖碗上的国潮祥云纹，来自 [carm-outsource/LIANYUN](https://github.com/carm-outsource/LIANYUN)（MIT，有改动），说明和许可全文见 `modeling/third_party/`，网页里附在 `third-party.txt`。刚体用 [cannon-es](https://github.com/pmndrs/cannon-es)（MIT）。照片里的品牌标志、聊天内容、门上告示的文字、动漫图案和玩偶角色都换成了中性的替代图案。原始照片不在这个仓库里。
