# 验收复核 · BA-050

在 Windows 下用 Blender 5.3.1、Cycles 和 NVIDIA OptiX 渲染。为检查依赖，在隔离目录 isolated/01_project 中单独放入 task_light.blend，重新打开并运行检查。复测时可从交付目录直接使用 01_project/task_light.blend。以下为命令与程序实际输出的摘录，省略本机路径及渲染进度行。

## 1　结构、关节与光源

```text
blender --background --factory-startup --disable-autoexec ./isolated/01_project/task_light.blend --python-exit-code 1 --python check_scene.py
scene: 5.3.1 | 309 objects, 21 materials, 3 bones, one animated camera
output: 1920x1080 | 240 frames | 24 fps | RGB16 PNG | Cycles 112 | AgX | AgX - Medium High Contrast
external references: 0 | simulation dependencies: 0
persistent render data: disabled | file path stamp: disabled
f001 | 6500 K | local Z deg -43.00 109.00 -61.00 | head min Z 320.3 mm | beam X    9.7 mm
f048 | 6500 K | local Z deg -42.82 108.69 -60.89 | head min Z 321.5 mm | beam X   10.0 mm
f072 | 6500 K | local Z deg -31.71  90.58 -57.51 | head min Z 394.7 mm | beam X   54.2 mm
f120 | 6500 K | local Z deg  -8.00  66.00 -67.00 | head min Z 441.4 mm | beam X  231.8 mm
f144 | 5415 K | local Z deg -11.51  77.45 -70.86 | head min Z 406.8 mm | beam X  196.6 mm
f156 | 4510 K | local Z deg -16.27  90.54 -75.22 | head min Z 363.3 mm | beam X  159.3 mm
f192 | 3000 K | local Z deg -25.00 113.00 -82.00 | head min Z 261.0 mm | beam X   96.1 mm
f240 | 3000 K | local Z deg -25.00 113.00 -82.00 | head min Z 261.0 mm | beam X   96.1 mm
240 frames: max pivot error 0.000069 mm | min shade clearance 261.04 mm | non-contact pairs 720 clear
camera: 240 distinct positions | key component bounds inside shot from f051
manual control: +6 deg elbow moves panel 41.69 mm | base stationary | restored
SCENE PASS
```

交付目录的复核方式如下。Blender 的命令行可执行程序名在 Windows 上通常是 blender.exe，未放入系统搜索路径时可用程序完整路径。仅在自愿复核时运行脚本。正常打开工程不需要执行脚本。

```text
blender --background --factory-startup --disable-autoexec 01_project/task_light.blend --python-exit-code 1 --python 08_preview/check_scene.py
```

扫描逐帧检查三条骨骼的轴心、底座固定性、灯罩与桌面的距离、光源跟随、冷暖关键帧及相机。几何检查覆盖下臂两根主梁、上臂主体和灯罩外壳及扩散片三组，两两检测共 720 次。轴销与轴承等有意连接的配合件不属于非接触测试。画面开头刻意使用特写，完整构图检查从第 51 帧开始。beam X 是面光源中心射线在桌面平面上的 X 坐标。

## 2　成片与图像

```text
python -B 08_preview/verify_media.py
runtime: 3.12.10 OpenCV 5.1.0 NumPy 2.5.5
rerender 001 | MAE 0.0150 | p99 0.2451 in 8-bit units
rerender 120 | MAE 0.0165 | p99 0.2412 in 8-bit units
rerender 240 | MAE 0.0172 | p99 0.2568 in 8-bit units
sequence: 240 unique RGB16 PNGs at 1920x1080, frames 0001-0240
H.264 main and preview decoded | 240 frames each, 24 fps, 10.000 s
largest per-frame sample MAE vs source | main 1.299/255 | preview 2.002/255
adjacent frame mean absolute difference | 0.342 to 5.812 /255
light 120 | affected pixels 70528 | mean RGB 160.1 170.1 184.6
light 240 | affected pixels 66186 | mean RGB 184.4 165.3 155.3
MEDIA PASS
```

该脚本在本机 Python 3、NumPy、OpenCV 环境执行，版本见输出。对比按第 1、120、240 帧的同一场景、相机、采样和色彩设置分别重渲。GPU 并行计算和降噪可能有极微小浮动，故比较解码后的像素而非 PNG 的文件时间或压缩字节。MAE 为平均绝对通道差，p99 为第 99 百分位，均折算到 0–255 尺度。另抽样比较每一帧视频与对应源图，核对两条视频帧数、时长及帧序。

工程关闭了 Cycles 的持续性数据（Persistent Data），保证直接跳到不同帧时重新计算反射。建议复核时保留该设置，避免沿用前一姿态的缓存。灯光对比详见 [对照说明](lighting/README.md)。开、关两图只切换灯罩内面光源的渲染可见性，棚灯、环境、扩散片和摄影机参数不变。对照图和全规格复渲图分开保存。

## 3　视频封装

以下命令在 task_light 目录使用 FFmpeg 9.0.2 执行。复测时请将输出另存到空目录，避免覆盖。

```text
ffmpeg -framerate 24 -start_number 1 -i 04_render/shot01/frame_%04d.png -frames:v 240 -map 0:v:0 -an -sn -dn -vf scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int -c:v libx264 -preset slow -crf 13 -g 24 -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -movflags +faststart -map_metadata -1 07_output/task_light.mp4
ffmpeg -framerate 24 -start_number 1 -i 04_render/shot01/frame_%04d.png -frames:v 240 -map 0:v:0 -an -sn -dn -vf scale=960:540:out_color_matrix=bt709:out_range=tv:flags=lanczos -c:v libx264 -preset medium -crf 22 -maxrate 1400k -bufsize 2800k -g 24 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -movflags +faststart -map_metadata -1 08_preview/shot01.mp4
```

## 4　完整性

根目录的 SHA256SUMS.txt 对逐帧、视频、源工程、文档与复核材料逐文件给出 SHA-256，不自我引用。可用支持 SHA-256 的工具从根目录按清单比较。PNG 发布版不含本机源工程路径，移除该元数据时逐文件核对了图像压缩数据块，没有改动像素。
