# glare-meter：用 MacBook 自带传感器比较座位的眩光

坐下以后跑一条命令，大约 5 秒就能得到这个位置的眩光数据。换个座位再跑一次，就能比出哪个位置更不晃眼。不需要额外的硬件：只用 MacBook 的**环境光传感器**和**前置摄像头**。

```
$ ./measure.sh spot1        # 第一个座位
$ ./measure.sh spot2        # 换座位以后
$ .venv/bin/python glare_meter/compare.py results/spot1/spot1.json results/spot2/spot2.json
```

| 指标 | spot1 | spot2 |
|---|---|---|
| 环境光（约 lux） | 226.1 | 71.6（-68%） |
| 强光源个数 | 5 | 2（-60%） |
| 过曝面积 % | 0.479 | 0.083（-83%） |
| 上半画面过曝 % | 0.699 | 0.166（-76%） |
| 亮度对比 × | 5.0 | 3.3（-34%） |
| 相对眩光指数 | 3.47 | 0.52（-85%） |

上面是一次真实测量（数据在 [`examples/`](examples/)）：第一个座位左后方有一条长线灯，会在屏幕上映出亮条；第二个座位身后基本是白墙，眩光指数降到约 1/7。

## 它是怎么工作的

```
环境光传感器 ──15 次读数，约 4.5 秒────────────────────────▶ 环境光（约 lux）
                                                              │
前置摄像头 ──90 帧，约 3 秒──▶ 取最后 30 帧平均 ──▶ 亮度图      │
                                   │                          ├──▶ results/<label>/<label>.json
                                   ├─ 过曝像素连成片 ──▶ 光源列表 │     results/<label>/<label>_annotated.jpg
                                   └─ 光源面积 ÷ 背景亮度 ──▶ 眩光指数
```

1. **读环境光**：Apple Silicon 的 Mac 没有公开读取环境光传感器的 API。[`als.py`](glare_meter/als.py) 用 `ctypes` 调用 IOKit 的私有接口 `IOHIDEventSystemClient`，读取环境光类型的事件（类型 12）。
2. **拍画面**：用 `ffmpeg` 的 avfoundation 输入连续拍 90 帧。前面的帧还在自动曝光，所以只把最后 30 帧取平均，这样也能减少噪点。
3. **找光源**：把画面换算成亮度，标出亮度 ≥ 245 的像素，在 4×4 的网格上把相邻的过曝像素连成一块，每块就是一个光源。
4. **算指标**：过曝面积、亮度对比和相对眩光指数，见 [docs/metrics.md](docs/metrics.md)。
5. **画标注图**：把光源用红框标出来，缩小以后保存，方便看是哪盏灯造成的。

摄像头对着你，所以它拍到的是**你身后和头顶的灯**，也就是会在屏幕上反光的那些灯。屏幕后面直射眼睛的灯，它看不到。

## 安装

需要 macOS（Apple Silicon 的 MacBook 上测试过）、Python 3.9 或更高版本，以及 `ffmpeg`。

```
brew install ffmpeg
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
chmod +x measure.sh
```

第一次运行时，macOS 会请求摄像头权限，要给你用的终端（Terminal / iTerm / VS Code 等）授权。如果没有弹窗、命令一直卡着，到"系统设置 → 隐私与安全性 → 摄像头"里手动打开。

## 使用

```
./measure.sh <名字> [摄像头编号]
```

- `<名字>` 是这次测量的标签，比如 `window-seat`。结果保存在 `results/<名字>/`。
- 摄像头编号默认是 `0`。用 `ffmpeg -f avfoundation -list_devices true -i ""` 查看所有编号。
- 测量的 5 秒里别动，也别用手挡住摄像头。
- 两个位置要能比，屏幕开合角度和坐姿要保持差不多。

## 隐私

- 拍下的原始画面放在临时目录，测完就删除。
- 只保留一张缩小的标注图，里面会有你的脸。`results/` 已经写进 `.gitignore`，不会被提交。
- 所有计算都在本地完成，不联网。

## 局限

- 所有数值都是**相对值**，只适合在同一台电脑上比较不同的座位。原因见 [docs/metrics.md](docs/metrics.md#为什么只能做相对比较)。
- 测不到直接眩光（屏幕后方、直射眼睛的光）。
- 环境光传感器用的是私有接口，以后的 macOS 版本可能会改。读不到时，工具只输出摄像头的指标。

## 文件

| 文件 | 作用 |
|---|---|
| `measure.sh` | 入口：同时读环境光和拍画面，再调用分析脚本 |
| `glare_meter/als.py` | 读取环境光传感器 |
| `glare_meter/analyze.py` | 找光源、计算指标、生成标注图 |
| `glare_meter/compare.py` | 把多次测量结果对比成一张表 |
| `docs/metrics.md` | 每个指标的含义和计算方法 |
| `examples/` | 一次真实测量的两个座位的数据（只有数字，不含图片） |
