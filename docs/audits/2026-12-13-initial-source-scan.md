# P0 上游项目初步源码扫描

> 状态：进行中（不是最终源码审计）
>
> 扫描日期：2026-12-13
>
> 本文只记录本轮实际读取到的仓库目录、README 和源码片段。未完整追踪调用链、未在本地构建、未做车辆实测的事项均明确标记为待验证。

## 1. 本轮检查范围

| 仓库 | 分支 | 本轮读取内容 | 当前结论 |
|---|---|---|---|
| OpenXPlay-Relay | main | README-zh.md、rust/Cargo.toml、carplay-airplay/src/lib.rs、递归文件树 | 存在 Linux Rust Receiver 及 iAP2/AirPlay 协议模块；尚未完成端到端调用链审计 |
| OpenXPlay-Stream | main | README-zh.md、递归文件树、部分 Web Receiver 文件 | 统一视频/音频/触控/按键输出模型；Web 输出仍标记开发中 |
| OpenXPlay-DiPlay | main | 递归文件树 | 可见 iAP2、AirPlay、MFi 相关实现文件；尚未追踪 Android 实际运行链路 |
| OpenCarPlay-LiveContainer | main | 递归文件树、VideoOutputServer.swift 部分内容、MFiIdentityImporter.swift | 存在 iPhone 原生接收、浏览器输出及身份导入相关实现；私有 API 使用和可运行性需继续审计 |

本轮检查的上游提交：

- OpenXPlay-Relay：`e87559a243df6bde35b7ecd0a19ee26e8d869474`
- OpenXPlay-Stream：`fd4fc810619ea6c1bf620876b661b359c2892588`
- OpenXPlay-DiPlay：`702f32566455279d09c970f527ad7dd266f591a4`
- OpenCarPlay-LiveContainer：`08c96469cad96904eb79948c8bb66a2e8ebfd710`

## 2. OpenXPlay-Relay 初步发现

来源：

- [README-zh.md](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/README-zh.md)
- [rust/Cargo.toml](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/rust/Cargo.toml)
- [carplay-airplay/src/lib.rs](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/rust/carplay-airplay/src/lib.rs)

已确认：

1. 项目有 Android 和 Linux 两种 Relay 运行形态。
2. Linux 版本使用 Rust；README 将 `direlay-linux` 描述为 Linux 中继程序，协议 crate 包含 `carplay-iap2` 和 `carplay-airplay`。
3. Linux 输出进程依赖 OpenXPlay-Stream 的 Rust 组件。
4. README 声明中继通过车机浏览器、MyLink 或 MyLife 等入口向车机输出；这属于项目文档陈述，不是目标林肯车型实测证据。
5. Relay 管理页面默认使用 6975 端口。
6. README 明确说明项目不包含 Apple MFi 配件身份凭据，使用者需自行提供。
7. `carplay-airplay/src/lib.rs` 暴露 RTSP、AirPlay Session、Screen Stream、Audio Stream、HID、MFi SAP 等模块；这是模块存在证据，尚不能单独证明每条功能链路完整可用。

## 3. OpenXPlay-Stream 初步发现

来源：

- [README-zh.md](https://github.com/OpenXPlay/OpenXPlay-Stream/blob/main/README-zh.md)
- [Web Receiver](https://github.com/OpenXPlay/OpenXPlay-Stream/tree/main/kotlin/web-receiver/receiver)

README 明确列出：

| 输出方式 | README 状态 | 说明 |
|---|---|---|
| Web | 开发中 | 车机浏览器通过安全 WebSocket 接收 H.264，并由 WebCodecs 解码；声明支持触控 |
| MyLink | 实验性 | 通过 Wi-Fi 与部分车机内置互联功能连接；声明支持触控 |
| DLNA Cast | 计划中 | 不支持触控 |

因此，当前不能把 Web 输出视为成熟、稳定、已适配林肯 SYNC+ 的功能。

README 还说明：

- 输入和输出通过统一 OXP-Stream 模型解耦。
- Kotlin、Rust、Web 三套运行时实现共享协议测试向量。
- Linux 输出端包含 MyLink Wi-Fi 连接相关组件。

以上是架构和文档证据；具体传输协议、缓冲策略、解码兼容性、触控回传和性能仍需读取实现并构建验证。

## 4. OpenXPlay-DiPlay 初步发现

递归文件树中存在以下实现文件：

- `shared/src/main/java/com/shilapi/xcertplay/airplay/AirPlaySession.kt`
- `shared/src/main/java/com/shilapi/xcertplay/airplay/ScreenStream.kt`
- `shared/src/main/java/com/shilapi/xcertplay/airplay/AudioStream.kt`
- `shared/src/main/java/com/shilapi/xcertplay/airplay/MfiSapAuthSetup.kt`
- `shared/src/main/java/com/shilapi/xcertplay/iap2/session/Iap2Session.kt`
- `shared/src/main/java/com/shilapi/xcertplay/mfi/Iap2MfiAuthenticationClient.kt`
- `shared/src/main/java/com/shilapi/xcertplay/transport/Iap2LinkEngine.kt`

这说明仓库包含相关协议模块；还需要继续确认调用入口、身份材料来源、认证流程、媒体数据是否到达输出层，以及 Android 平台限制。

## 5. OpenCarPlay-LiveContainer 初步发现

递归文件树中存在：

- `App/NativeReceiver.swift`
- `App/DirectAccessoryTransport.m`
- `App/AccessoryIdentityStore.swift`
- `App/VideoOutputServer.swift`
- `App/CarLifeOutput.swift`
- `App/CarLinkDirect.swift`
- `Sources/TDSCarKitCore/MFiIdentityImporter.swift`

本轮读取到的 `MFiIdentityImporter.swift` 片段表明：

- 支持解析 PKCS#7/X.509 证书材料。
- 支持多种 P-256 私钥格式归一化。
- 会检查私钥公钥与证书匹配。
- 会执行签名/验签自检并计算叶子证书 SHA-256 指纹。

**边界：** 文件解析、密钥匹配和本地签名自检不等于 Apple 授权，也不能证明所持身份可用于正式 CarPlay 配件认证。

`VideoOutputServer.swift` 片段可见浏览器客户端状态、H.264/H.265 参数记录、WebSocket 发送、音频数据封装、触控回调、积压控制和关键帧恢复等逻辑。还需完整追踪 NativeReceiver 到 VideoOutputServer 的调用链及实际浏览器页面协议。

## 6. 许可证初步风险

| 仓库 | 已读取到的许可证信息 | 风险 |
|---|---|---|
| OpenXPlay-Relay | README 声明 AGPL-3.0；部分 `carplay-iap2`、`carplay-airplay` 和少量网络代码为 GPL-3.0；存在 NOTICE 附加署名要求 | 高，复用前必须做派生关系和分发/网络使用义务审查 |
| OpenXPlay-Stream | README 声明 AGPL-3.0；存在 NOTICE 附加署名要求 | 高，需评估网络使用源代码提供义务 |
| OpenXPlay-DiPlay | 文件树存在 LICENSE、NOTICE 和第三方许可证文档 | 待读取许可证正文和逐目录来源 |
| OpenCarPlay-LiveContainer | 文件树存在 LICENSE、LICENSES、THIRD_PARTY_NOTICES.txt | 待读取许可证正文和第三方依赖清单 |

当前不建议直接复制上游代码到本仓库。先做许可证矩阵，明确独立实现、链接依赖、修改分发和网络提供服务的义务。

## 7. 对目标车辆的判断

当前没有证据证明 2022 款中国大陆版林肯冒险家 SYNC+ 支持：

- 可供用户访问且允许加载自定义页面的浏览器；
- WebCodecs / MSE；
- OpenXPlay MyLife / MyLink 协议；
- OpenXPlay MyLink 与本车内置 CarLink/CarLife 互通；
- 可用外部视频输入通道。

OpenXPlay README 自己也说明 MyLink/MyLife 是其自有连接方式，仅与部分车机内置 CarLink/CarLife 功能部分兼容，不代表完整兼容或厂商认证。

**当前结论：目标车机显示入口尚未证实。不能据此承诺无改造显示可实现。**

## 8. 下一轮审计任务

### A. Relay 调用链

- 从 Linux 主入口追踪蓝牙发现、iAP2 建链、身份认证、AirPlay RTSP 和媒体会话。
- 定位 MFi 身份加载配置及真实认证调用点。
- 追踪 ScreenStream/AudioStream/HID 到 Stream Hub 的完整链路。
- 区分已实现、部分实现、实验性和仅定义未调用的代码。

### B. Stream 输出链路

- 追踪 Relay 到 Stream 的进程间协议。
- 读取 Web Receiver 的协议、解码器选择、音频播放和触控上行实现。
- 读取 MyLink 输出握手、Wi-Fi 建链、认证、媒体传输和车机输入回传。
- 检查错误恢复、队列积压、关键帧请求、音画同步。

### C. LiveContainer 调用链

- 读取 NativeReceiver、DirectAccessoryTransport、AccessoryIdentityStore。
- 判断私有框架调用和系统权限边界。
- 追踪视频、音频、触控从 Receiver 到各 Output 的路径。
- 检查原生安装、签名、后台运行和 iOS 版本限制。

### D. 目标车辆 P0 实车核查

需采集：

- SYNC+ 软件版本、硬件版本和车辆配置。
- 车机主界面、应用列表、设置页面和连接页面照片。
- 浏览器/MyLife/MyLink/CarLink/CarLife 是否存在及其启动路径。
- 车机 USB 接口的用途和设备识别行为。
- 车机 Wi-Fi 网络功能和手机热点连接行为。
- 如有浏览器，实际打开测试页面，测量 WebSocket、H.264/WebCodecs 能力。

所有实车能力以该车型和软件版本的实测为准。

## 9. 当前阶段结论

- OpenXPlay 有值得继续深入审计的 Linux Rust Receiver、Android DiPlay Receiver 和 Stream 输出架构。
- OpenXPlay-Stream 的 Web 输出尚处于开发中，MyLink 仍为实验性，不能直接认定成熟可用。
- LiveContainer 有较丰富的 iPhone 接收与浏览器输出代码，但仍需审计私有 API、系统限制和完整调用链。
- MFi 身份材料是独立的授权和供应链问题，不能通过生成自签名证书解决。
- 最大未决项仍是林肯 SYNC+ 是否有可用显示入口。

**建议：继续 P0 源码审计和实车入口取证；暂不进入整车集成开发。**
