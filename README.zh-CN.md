# UniXNU sheng（Akie 定制与实验 Fork）

[English](README.md) · [上游原仓库：UniXNU/UniXNU-sheng](https://github.com/UniXNU/UniXNU-sheng)

> **本 Fork 说明**  
> 本仓库是 [UniXNU/UniXNU-sheng](https://github.com/UniXNU/UniXNU-sheng) 的个人定制与电源/休眠实验分支，实机验证环境为 **小米平板 6S Pro（`sheng`，国行 HyperOS `OS3.0.306.0.WNXCNXM`，12 GB / 256 GB）**，目标系统 **macOS 27.3（`26C5035r`，16K，NativeMetal）**。

## 分支说明（不知道看哪个分支先看这里）

| 分支 | 定位 | 说明 |
| --- | --- | --- |
| [`main`](https://github.com/AkiYaYer/UniXNU-sheng/tree/main) | **稳定版基线** | 基于上游 `v1.1.2`（`d08f67e1`），主要定制了 CI 打包工作流（补齐 Touch ID 双指纹固件提取、构建机选择、缓存与失败重试）。适合日常稳定使用。 |
| [`experiment/akie-power`](https://github.com/AkiYaYer/UniXNU-sheng/tree/experiment/akie-power) | **Akie Power V5（实验版）** | 整合了上游尚未合并的电源、休眠与显示相关开放 PR（`#380`、`#389`、`#406`、`#408`、`#409`），并加入了蓝牙休眠与快速按电源键唤醒的本地修复。 |

## `experiment/akie-power`（V5）的主要改动

1. **深度休眠与待机功耗优化（整合 `#389`、`#408`）**
   - 引入 `QcomPMGR` 并默认开启全 APSS 集群深睡（`0x4100c344`），将整晚待机掉电从原版约 5–7%/小时 降至约 **1%/小时**（V4B 12 小时实测约 12%，V5 隔夜待验收）。
2. **蓝牙与 Wi-Fi 休眠稳定性修复（V2 / V5）**
   - 默认保持 Wi-Fi（`kern.unixnu_wifi_sleep_off=0`）与蓝牙（`kern.unixnu_bt_sleep_mode=0`）供电不冷断电，避免唤醒后掉网或蓝牙无法扫描；
   - V5 将蓝牙 UART 挂起推迟到优先级休眠通知（`registerPrioritySleepWakeInterest`），并等待 `0x2042` 扫描停止指令应答完成后再挂起，修复此前 10 秒 HCI 超时导致 `bluetoothd` 反复重启的问题，补充 `kern.unixnu_bt_diag` 诊断计数。
3. **息屏/休眠过渡期快速按电源键唤醒（V5）**
   - 修复锁屏后数秒内再次按电源键无法立即亮屏的问题：在 `WillSleep` 阶段识别开盖状态下的第二次电源键按下，吞掉释放沿防止二次休眠，并在未设置用户定时器时配置 1 秒备用唤醒。
4. **外接显示、鼠标流畅度与电池遥测（V3 / V4B）**
   - 合入 `#380` 修复扩展坞 HDMI 外接显示的单平面 `&BGA` 步幅问题（实测 2560×1440 可正常输出）；
   - 合入 `#406` 内屏 DPU 内容/光标调度器改善移动鼠标时的窗口跟手性（可用 boot-arg `dpu-sched=0` 关闭对照）；
   - 合入 `#409` 的 `AppleSmartBatteryPack` / `AppleSmartBatteryBank` 节点，同时保留 `ShengBattery` 主类名以兼容 UniasNU 的 CPU/GPU 温度监控。

## 当前已知限制与待实测项（V5）

- **隔夜待机待验收**：V5 已通过快速按键唤醒、合盖唤醒和 2 分钟深度休眠实测（`bluetoothd` PID 不变、无 `0x2042` 超时），8–12 小时整晚待机与蓝牙稳定性仍在验证中。
- **深睡后 Touch ID 待验证**：`QcomPMGR` 中指纹供电 `ldob9` 允许深睡断电，经历真实 APSS 深睡后指纹是否需要复位仍有待实机确认。
- **扩展坞 HDMI 外接屏帧率偏低**：扩展坞 HDMI 可正常出图，但拖动窗口/滑动鼠标体感不如 120 Hz 平板内屏流畅（当前外接显示驱动 `ShengExternalDisplay` 为单层输出、无独立硬件光标层，移动鼠标需 GPU 重绘整屏，属于架构限制而非 V5 新回归）。
- **USB-C 直连 DP**：实测直连线未协商成功（扩展坞 HDMI 正常），疑似线材或显示器兼容问题。
- **使用提醒**：试用实验镜像时请先用 `fastboot boot` 临时启动，并在引导菜单选择 **Boot**；保留现有 macOS 数据升级时**切勿选择 Initialize**，运行 CI 时取消勾选 `init_data`。

---

## 上游 UniXNU sheng 原版说明

属于 [UniXNU](https://github.com/UniXNU/UniXNU)。小米平板 6S Pro 12.4 (`sheng`, SM8550)，基于 [UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common)。

主力目标：**macOS 27.3 (`26C5035r`)** (16K CPU / 4K GPU 混合页，`NativeMetal`)。
iPadOS (`27` / `26` / `17`) 近期未维护，仍需测试。

## 硬件与特性状态 (macOS 27.3)

| 项目 | 状态 | 关键特性 |
| --- | --- | --- |
| CPU | ✅ 可用 | SM8550 8 核，16K/4K 混合页，Edge，DVFS，DDR BCM，温控 |
| GPU | ✅ 可用 | Adreno 740 (`NativeMetal`)，DCVS，LLCC |
| 内屏显示 | ✅ 可用 | 120 Hz 双 DSI，DPU 9.0 四层直出，UBWC 4.0，硬件 VSync，背光 |
| 外接显示器 | ✅ 可用 | USB-C DP Alt-Mode，DPU 9.0 UBWC 4.0，硬件 VSync，热插拔 |
| 视频硬解 | ✅ 可用 | `QcomIris` + VideoToolbox 硬解 (H.264 / HEVC / VP9 / AV1) |
| 存储 | ✅ 可用 | 原生 UFS 根分区，持久化 APFS Data |
| 触控 | ✅ 可用 | Novatek SPI 触控，防误触，唤醒恢复 |
| 键盘与输入 | ✅ 可用 | 磁吸 Pogo 键盘套，触控板，背光，霍尔合盖，外接 USB/蓝牙键鼠 |
| USB-C 与 OTG | ✅ 可用 | DWC3 Device + xHCI Host/OTG (硬盘/扩展坞)，UCSI，PS5169 |
| Wi-Fi 与网络 | ✅ 可用 | WCN7850 2.4/5 GHz，AWDL，USB 有线网卡 |
| AirDrop | ✅ 可用 | 仅所有人 |
| 蓝牙 | ✅ 可用 | WCN7850 HCI，音频与 HID |
| 音频与麦克风 | ✅ 可用 | 8 扬声器 Dolby/CS35L43 HAL，4 麦 SoundWire |
| 电池与充电 | ✅ 可用 | 双电量计，PD/MiPPS，官方温控与旁路，Pogo 协同 |
| 休眠与唤醒 | ✅ 可用 | 息屏待机，合盖/电源键休眠唤醒，核级 PSCI 休眠 |
| 光线传感器 | ✅ 可用 | QMI/SNS ALS 自动亮度 |
| Touch ID | ✅ 可用 | 原生 Touch ID（FPC1020 + `NativeTouchID` / `sheng-biometricd`，自动提取 TA） |
| 按键与指示灯 | ✅ 可用 | 电源/音量键，状态 LED |
| 摄像头 | ✅ 可用 | Virtual UVC 1.1 (物理 `QcomCamera` 需 `cam=1`) |
| Apple 服务 | ✅ 可用 | Apple ID / iCloud，App Store，AirPlay，Apple Music |

### 核对内屏实际图层数

在 macOS 27.3（`26C5035r`）内屏播放原生视频时，间隔几秒运行两次
`sysctl -n kern.unixnu_disp_diag`，比较 `[dpu9 layers]` 中 **latched**
从零层到四层的各项增量。默认启用 4 层（槽位 3 为专用光标），合成器可能把多个窗口合成一张表面。

`[dpu9 motion]` 统计成功提交。`flip` 更新地址，`cursor` 移动光标，
`combined` 在同一次刷新中移动专用光标并切换桌面缓冲区，`video` 移动视频层，
`full` 完整配置显示通路。`split_crop` 和 `fallback` 是其中的子集。
提交后可能还在等待面板，请单独检查锁存计数。

`[dpu9 video]` 统计视频提交和退出视频的过渡帧。提交后，只有 CTL 刷新位清零、
左右两路 DSI 计数都推进，`done` 才会增加。`wait_left` 和 `wait_right`
分别统计单独等待左路和右路的提交次数。`catchup` 记录较慢一路追赶、另一路未动的情况。
若停显替换了待确认的刷新，可查看 `superseded`。

在 `26C5035r` 上，sheng 构建脚本会校验固定版本 GopFramebuffer
`9c23b508` 的两个源文件，只在构建目录内为副本应用补丁。
升级依赖时，请一并复核补丁和 `scripts/sheng_dpu9_frontend.py` 中的两组摘要。
iPadOS 继续使用共享前端。可用 `dpu-layers=1` 对照单层模式。

**待实机复测。** 关闭录屏和镜像，使用两路不同的原生视频，分别测试并排和画中画。
每段测试时移动光标，对比前后计数。

- `[planes in]` 显示各槽位的表面更新与 YUV 请求接收情况。若 YUV 计数没有增加，
  视频可能已被应用或合成器合并。
- `[planes out] desktop_pair_cursor` 只在同一帧确认显示覆盖内屏的 RGB 层、两块独立
  视频缓冲区和第 3 号槽位的小型顶层 RGB 表面后增加。掩码记录最后确认的一帧，
  `active=f yuv=6` 是其中一种布局。
- `[video store]` 记录等待生产者完成后对更新的 NV12、P010 视频平面的写回。
  检查 `fail`、`stale` 的增量和高分辨率播放时的 `max_us`。

在平板上为每个场景各采集一对样本。首行包含本次启动的标识，请勿公开原始文件。

```sh
(sysctl kern.bootsessionuuid && sysctl -n kern.unixnu_disp_diag) > before.txt
# 完成本段测试后再运行下一行。
(sysctl kern.bootsessionuuid && sysctl -n kern.unixnu_disp_diag) > after.txt
```

在主机上运行 `python3 scripts/read-dpu9-frames.py before.txt after.txt`。
退出码 0 表示 `latched4`、`four_dual` 和 `desktop_pair_cursor` 均有增加。
退出码 1 表示本段没有确认这一组合，2 表示样本不可比较。
即使确认了层数，也要检查 `store_fail`、`stale` 和实际画面。

[主机检查命令](README.md#checking-internal-display-layers)使用相邻目录中的固定版本依赖。
也可用 `--gop` 和 `--kit` 指定前端测试的依赖路径。

## 构建、CI 与刷入教程

### 1. Fork 并选择 Release

Fork [UniXNU/UniXNU-sheng](https://github.com/UniXNU/UniXNU-sheng)。从最新 Release Tag 或 `main` 运行 CI。

> **说明**：[configs/companion-pins.toml](configs/companion-pins.toml) 会自动固定 `UniXNU`、`NativeMetal` 与 `uefi-sheng` 提交，`unixnu_ref` 和 `nativemetal_ref` 留空即可。

### 2. 账号、Seed 与 Data 大小

- **用户名 / 密码**：默认管理员 `unixnu` (自动登录、跳过 OOBE)。在仓库 Secret 添加 `UNIXNU_LAB_PASSWORD` (未设置则默认 `password`，首次登录后请修改)。本地构建可用 `make-macos-data-seed.py --user NAME:PASSWORD`。
- **Seed (可选)**：输入 `unique_chip_id` 或 Secret `UNIXNU_UNIQUE_CHIP_ID` (8 位十六进制，默认 `00000001`)。首次初始化 Data (`aks-data-identity=2`) 会为每台设备生成独立 AKS 身份，日常启动/升级默认 `aks-data-identity=1` 以保留现有钥匙串与 Apple ID 登录；自定义 Seed 同时分配独立 Wi-Fi/蓝牙 MAC。
- **Data 大小 (`data_size_gib`)**：默认 `210` GiB (iPadOS 27 为 `215` GiB)。双系统或分区小于 210 GiB 时按需填写 (仅 `init_data=true` 时生效)。

### 3. 可选专有文件 (Apple Music)

- **Apple Music FairPlay (可选)**：默认通过 `MusicBridge` (EME) 播放。如需原生 FairPlay，从 `arm64-v8a` Android 版 Apple Music APK 提取 `libCoreFP.so`、`libFPDIFor3P.so`、`libCoreADI.so`、`libCoreLSKD.so`、`libstoreapi.so` 到平板 `/private/var/db/unixnu-corefp/lib/` 并重载 `org.unixnu.corefp-helper`。

### 4. 下载 Apple 官方固件并构建根镜像 (首次安装)

1. 下载官方 `UniversalMac_27.3_26C5035r_Restore.ipsw` (链接见 `UniXNU/profiles/os/macos-27.3-26C5035r/profile.toml`)。
2. 按 [双系统分区指南](https://unixnu.com/porting/dual-system-partition) 分区 (或独占 `userdata`)。
3. 将 `UniXNU` 检出到 `configs/companion-pins.toml` 中固定的提交，并生成 `userdata-root.img`：

```sh
./unixnu build userdata -D ../UniXNU-sheng --os macos-27 --ipsw /path/to/UniversalMac_27.3_26C5035r_Restore.ipsw --dry-run
./unixnu build userdata -D ../UniXNU-sheng --os macos-27 --ipsw /path/to/UniversalMac_27.3_26C5035r_Restore.ipsw
```

### 5. 运行 CI

在 Fork 中进入 **Actions -> `package` -> Run workflow**，选择最新 Release Tag 或 `main`，`unixnu_ref` 和 `nativemetal_ref` 留空即可（由 `configs/companion-pins.toml` 自动固定），设置 `os=macos`、`page_size=16k`、`ram` (`8gb`/`12gb`/`16gb`/`all`)、`init_data=true` 及 `data_size_gib` (按需)。下载 `images-macos-16k-*` (建议备份 `installation-seed-macos-16k`)。

### 6. 刷入 (按内存 SKU 匹配 Boot)

```sh
# 首次安装：刷入根镜像
fastboot flash userdata out/sheng/macos-27.3-26C5035r/sheng_macos/userdata/userdata-root.img
fastboot reboot bootloader

# 按内存选择 boot-8gb.img / boot-12gb.img / boot-16gb.img
fastboot boot boot-8gb.img
# 或刷入当前槽位 (boot_a / boot_b)
fastboot flash boot_a boot-8gb.img
```

## 开发记录与许可证

子系统记录见 [porting.toml](porting.toml)。采用 [BSD-2-Clause-Patent](LICENSE) 许可证。
