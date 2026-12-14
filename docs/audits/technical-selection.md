# LinkCarPlay 技术选型与开源源码审计

> 文档状态：审计结论（源码静态审查；尚未完成目标车辆实测）
>
> 审计日期：2026-12-14
>
> 适用目标：2022 款中国大陆版林肯冒险家，原厂 SYNC+；优先实现 iPhone Apple CarPlay。
>
> 核心约束：不刷机、不破解、不向原车机安装 APK、不修改原厂车机系统、不改造原车线路、不接入或干预 CAN。

## 1. 结论摘要

**当前推荐：以 OpenXPlay Relay + OpenXPlay Stream 作为系统架构和 MyLink 输出主参考；CarPlay Receiver 层优先复用 OpenXPlay-DiPlay / OpenXPlay-Relay 已有实现；用 AllPlay 交叉审计 CarPlay 协议；WheelPlay 仅参考媒体管线、诊断和模块化设计。暂不启动自研完整 CarPlay 协议栈。**

但本项目仍有两个前置闸门没有通过：

1. **目标 SYNC+ 是否确实支持 OpenXPlay 的 MyLink 输出，尚无目标车辆实测证据。** OpenXPlay 的 Lincoln Corsair 方法选择 URL（`brand=lincoln&model=corsair&step=method&method=mylink`）只能证明其向导提供该车型上下文下的 MyLink 选项，不能证明 2022 中国大陆版 SYNC+ 的具体软件版本已通过实车验证。
2. **可合法使用的 Apple MFi 配件身份尚未落实。** 不能把普通自签名密钥、OpenXPlay 的 Clink 认证身份，或 DiPlay 中来源和授权状态未解决的实验性身份当作可用于正式接入的 MFi 身份。

因此，本次审计给出的是**有条件的技术选型**，不是“已经证明能在目标车辆实现 CarPlay”。在显示入口和身份两项阻塞解除前，不应投入完整车载产品开发。

## 2. 审计范围与证据口径

本次审查了以下仓库的 README、协议说明、关键源码和许可证文件：

| 项目 | 本次审查内容 | 结论用途 |
|---|---|---|
| [OpenXPlay](https://github.com/OpenXPlay/OpenXPlay) | 总体架构、Relay/Stream 分工 | 主架构参考 |
| [OpenXPlay-Relay](https://github.com/OpenXPlay/OpenXPlay-Relay) | Android BLE、Wi-Fi 连接流程、Linux Relay、构建与许可证说明 | Relay 与车机连接参考 |
| [OpenXPlay-Stream](https://github.com/OpenXPlay/OpenXPlay-Stream) | ClinkOutput、认证、RTSP/WFD 风格协商、媒体输出 | MyLink 输出主参考 |
| [OpenXPlay-DiPlay](https://github.com/OpenXPlay/OpenXPlay-DiPlay) | 接收端定位、支持范围、身份说明 | CarPlay Receiver 来源评估 |
| [AllPlay](https://github.com/UnmetDecade/AllPlay) | README、协议笔记、MFi 前置条件 | 协议交叉验证 |
| [WheelPlay](https://github.com/fython/wheelplay) | README、认证资源导入、投影架构和上游说明 | 媒体/诊断参考 |
| [CatPlay](https://github.com/catplay-labs/catplay) | README、支持硬件和车型兼容范围 | 协议研究，不作为当前部署方案 |
| [CarWithin / OpenCarPlay-LiveContainer](https://github.com/shenming268/OpenCarPlay-LiveContainer) | README、iOS 私有接口、浏览器/仪表输出方向 | iPhone 本机路线参考 |

证据分级：

- **源码/文档已确认**：在公开仓库中看到明确实现或项目自述。
- **合理推断**：由源码调用关系、模块边界或协议流程推导，仍需运行验证。
- **目标车待验证**：没有 2022 中国大陆版林肯冒险家 SYNC+ 的实测记录。
- **未确认**：公开材料不足，不能据此作肯定结论。

源码审计不是完整的构建审计：本次没有在本地逐仓库拉取全部依赖、编译所有目标平台或连接真实 iPhone/车机。项目 README 中的硬件测试结果属于上游项目自述，不能替代本项目独立复测。

## 3. 目标架构与关键链路

建议保留输入端、会话/媒体层和车机输出端解耦：

```
iPhone
  │  Apple CarPlay：Bluetooth / iAP2 bootstrap + Wi-Fi / AirPlay session
  ▼
CarPlay Receiver（Android 或 Linux Relay）
  │  Projection Session：video / audio / touch / keys
  ▼
Session Core + Media / Input Pipeline
  │
  ▼
MyLink Output Adapter
  │  BLE 发现/握手 → 车机 Wi-Fi → TCP 会话/RTSP 风格协商/RTP 媒体/UIBC 输入
  ▼
SYNC+ 原有互联入口（目标车型待实测）
```

必须区分三个名称：

- **MyLink**：OpenXPlay 对外提供的连接方法名称。
- **Clink**：OpenXPlay-Stream 源码中的实现模块/包名，例如 `ClinkOutput`、`ClinkSession`。
- **CarLink**：部分车机已有的互联功能名称。它与 OpenXPlay 的 MyLink 不是同一个项目或同一套实现。

OpenXPlay-Stream README 将 MyLink 标记为 **Experimental**；项目说明也明确表示 MyLink/MyLife 是 OpenXPlay 自己的连接方法，只在部分车机上与内置 CarLink/CarLife 功能兼容，且不代表厂商认证或原生兼容。

### 3.1 MyLink 输出侧源码审计

关键文件：

- [ClinkOutput.kt](https://github.com/OpenXPlay/OpenXPlay-Stream/blob/main/kotlin/clink/src/main/kotlin/org/openxplay/stream/clink/ClinkOutput.kt)
- [Auth.kt](https://github.com/OpenXPlay/OpenXPlay-Stream/blob/main/kotlin/clink/src/main/kotlin/org/openxplay/stream/clink/protocol/Auth.kt)
- [WfdSource.kt](https://github.com/OpenXPlay/OpenXPlay-Stream/blob/main/kotlin/clink/src/main/kotlin/org/openxplay/stream/clink/wfd/WfdSource.kt)
- [AndroidClinkLink.kt](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/android/app/src/main/java/org/openxplay/direlay/clink/AndroidClinkLink.kt)
- [BleExchange.kt](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/android/app/src/main/java/org/openxplay/direlay/clink/BleExchange.kt)
- [AndroidCarlinkWifi.kt](https://github.com/OpenXPlay/OpenXPlay-Relay/blob/main/android/app/src/main/java/org/openxplay/direlay/clink/AndroidCarlinkWifi.kt)

源码可确认的职责：

1. Android Relay 使用 BLE GATT 与车机进行发现和握手。
2. BLE 交换流程会解析车机返回的连接信息；相关结构包含 SSID、PSK、MAC、频率、端口和连接类型等字段。
3. Android 侧通过 `ConnectivityManager`、`WifiNetworkSpecifier` 等 API 请求加入指定 Wi-Fi 网络，并监控网络可用/丢失状态。
4. Stream 的 Clink 输出负责会话生命周期、媒体队列、音视频数据发送和诊断。
5. Clink 认证代码实现 P-256 相关密钥/签名协商；WfdSource 负责 RTSP/WFD 风格的能力协商，源码声明 H.264 等视频能力、AAC 音频能力和 UIBC 键盘/多点触控能力。
6. 输出链路并非简单 HTTP 网页推流，而是包含连接发现、认证、会话协商、媒体传输和输入回传的专用协议流程。

边界与风险：

- 不应将其笼统称为“完整标准 Miracast 实现”；更准确的描述是源码实现了 RTSP/WFD 风格协商和 RTP 媒体传输，并包含 OpenXPlay 自身的认证与输入处理。
- Stream README 将 MyLink 输出标为 Experimental。
- Clink 的 P-256 身份/信任存储用于该输出协议的对端认证，**不等于 Apple MFi 配件身份**。两者不能混用。
- 车机是否广播对应 BLE 服务、是否接受该协议、协商出的分辨率/音频/触控能力是否与本车固件匹配，均须目标车实测。

### 3.2 Relay 网络和外部设备约束

OpenXPlay-Relay 提供 Android 和 Linux 两条实现：

- Android：Kotlin 应用，使用 DiPlay 作为 CarPlay Receiver，并集成 Kotlin Stream 输出。
- Linux：Rust CarPlay Receiver 与独立 Stream 输出进程；支持面向小型 Linux 设备的构建。
- 两端提供 Web 管理界面用于配置 Wi-Fi、iPhone 配对和输出方式。

Android 网络 API 和 Wi-Fi 资源竞争是实际约束。上游代码对 Android 版本、Wi-Fi 开关、MyLink 与 Wi-Fi Direct 的冲突及重连作了专门处理。不能假设一块 Wi-Fi 网卡可以无条件同时维持 iPhone 无线 CarPlay 链路和车机 MyLink 链路。

部署候选：

- **Android Relay 手机**：适合先做协议/连接验证，但必须实测其 Wi-Fi 角色切换、热点与上游 Wi-Fi 并存能力、后台限制和持续运行。
- **Linux Relay 盒子**：更适合长期固定部署，但需按实际链路配置 Wi-Fi 接口；若要同时承担 iPhone 无线接入和车机 Wi-Fi 接入，可能需要双 Wi-Fi 适配器或其他经验证的网络拓扑。
- **M1 Mac**：可用于源码阅读、构建和协议实验；不是 OpenXPlay Linux Relay 的直接车载部署目标，不能因为 macOS 可运行 AllPlay 就推断它可直接替代 Android/Linux Relay 的全部功能。

以上外置设备均不要求改造原车线路，但需要独立供电、固定和网络连接；具体车载供电方式需后续设计。

## 4. 候选项目逐项评估

### 4.1 OpenXPlay Relay + Stream：主线

**适合复用/跟进：**

- Relay 生命周期、配置管理、连接状态和诊断框架。
- Android BLE GATT 连接与车机参数交换流程。
- Android Wi-Fi Network 请求、网络观察和重连策略。
- Stream 的统一 Projection Session 模型与输出接口。
- Clink/MyLink 输出实现，包括会话、认证、媒体队列、RTP 发送和 UIBC。
- Kotlin 与 Rust 两种运行平台的职责划分。

**不应直接认定已解决：**

- 目标林肯 SYNC+ 的车型/固件兼容。
- Apple MFi 身份来源。
- 目标车机音频回传、麦克风、旋钮和方向盘按键能力。
- 单 Wi-Fi/双 Wi-Fi 的实际硬件部署方案。
- 端到端延迟、长稳和自动重连指标。

**选型：主参考；优先复用其 MyLink 输出和 Relay，不另起炉灶重写。** 是否直接 fork/依赖上游代码，须先确认 AGPL/GPL 合规和版本锁定策略。

### 4.2 OpenXPlay-DiPlay / DiPlay：Receiver 来源

OpenXPlay Android Relay 使用 OpenXPlay-DiPlay 作为 CarPlay Receiver。DiPlay 的上游项目原本主要面向允许安装 APK 的 BYD Android 车机；OpenXPlay 将其作为外置 Android Relay 的接收端组件使用。

可复用方向：

- CarPlay Receiver 协议和媒体接入代码。
- 已有的音视频、触控和会话处理实现。
- OpenXPlay 已经做过的 Relay 集成适配。

重要限制：

- DiPlay 原始产品面向 BYD Android 车机，不代表林肯 SYNC+ 可安装或可运行它；本项目也不允许在原车机安装 APK。
- OpenXPlay Relay 的用途是把 DiPlay 放在外置 Android Relay 手机上，而不是安装到林肯车机。
- DiPlay README 声明其公开版本包含从公开 Carlinkit 固件恢复的实验性 accessory identity；该身份可被提取，项目没有声称它是为 DiPlay 新签发的 MFi 身份，未来 iOS 接受度、分发适用性和可靠性未解决。
- **不得把该实验性身份复制进 linkCarplay 或作为正式方案的 MFi 资源。** 只能研究协议实现；身份材料应与代码复用决策隔离。

**选型：Receiver 代码优先通过 OpenXPlay Relay 已定义的依赖关系复用；身份材料不复用。**

### 4.3 AllPlay：协议交叉审计和备选 Receiver

仓库：[UnmetDecade/AllPlay](https://github.com/UnmetDecade/AllPlay)

README 声明它是 C++17 车机侧 CarPlay Receiver，公开实现覆盖无线 CarPlay 的 Bluetooth iAP2 触发、mDNS、AirPlay RTSP、加密视频/音频流和触控回传；项目列出 Android、HarmonyOS、Linux、macOS 等平台，并区分真实硬件验证与仅协议实现的部分。

重点参考：

- iAP2 链路层与 CSM 消息流程。
- MFi-SAP 认证流程。
- Bonjour/mDNS 发现和 AirPlay RTSP 会话。
- `/pair-setup`、`/pair-verify`、`/auth-setup`、SETUP/RECORD。
- 视频/音频数据流解密、时间戳和 HID 输入回传。
- 平台适配与统一 Projection Backend 抽象。

不直接作为 MyLink 输出实现的原因：

- AllPlay 是 CarPlay Receiver，不实现 OpenXPlay 的 MyLink/Clink 车机输出协议。
- 它的 MFi identity 仍要求使用者自行提供 Apple 签发证书和相应私钥；自签名材料只适合有限开发测试，不是正式可用身份。
- AllPlay 基于 DiPlay/xcertplay 的 GPL-3.0 协议事实和实现来源，需审查其第三方声明和 GPL 义务。
- 将其 C++ 核心合并进 OpenXPlay AGPL/GPL 组合项目之前，必须做许可证兼容性和代码来源审查。

**选型：作为协议正确性对照、测试向量和备选 Receiver 研究对象；第一阶段不把它作为主实现。**

### 4.4 WheelPlay：媒体管线与诊断参考

仓库：[fython/wheelplay](https://github.com/fython/wheelplay)

WheelPlay 基于 DiPlay/xcertplay，提供 Android CarPlay 接收端和浏览器投影；README 说明支持 USB/无线 iPhone 输入、WebRTC H.264/HEVC 透传、JPEG/WebP 回退、浏览器触控和本地配对。其 CarPlay 认证资源需要用户导入；公开 CI 构建不内置这些资源。

可参考：

- 输入源插件/投影源抽象。
- WebRTC 媒体传输、编解码回退和浏览器会话配对。
- 音频路由、触控事件和诊断日志。
- 认证资源导入与本地安全存储的产品化设计。
- 连接阶段可观测性、性能统计和故障报告。

不作为主输出路线的原因：

- 其主要输出端是车机浏览器，当前项目没有目标 SYNC+ 浏览器可用的实证。
- 它没有实现 OpenXPlay 的 MyLink 输出。
- WheelPlay 为 GPL-3.0，不能忽略代码合并后的许可证义务。

**选型：只参考架构和诊断设计；不把浏览器输出作为当前主线，也不直接移植大块代码。**

### 4.5 CatPlay：协议研究，不纳入当前产品路线

仓库：[catplay-labs/catplay](https://github.com/catplay-labs/catplay)

README 自述以 Rust 实现 CarPlay 发送端/接收端协议，包含 AirPlay、HomeKit、MFi 和 iAP2；运行目标主要是支持的无线 CarPlay Dongle 和其定制 Yocto 固件。README 列出若干特定芯片、无线模块和车型兼容记录，同时指出不同车机仍可能存在兼容问题。

价值：

- 可作为 Rust 语言下协议模块和状态机实现的研究样本。
- 有助于理解接收端与发送端协议角色、iAP2/蓝牙/USB 组合。
- 可对照 OpenXPlay/AllPlay 的协议实现边界。

不纳入主线的原因：

- 项目依赖专用 MFi 芯片/硬件环境和定制固件部署。
- 主要路径涉及刷写无线 CarPlay 盒子固件，与当前“不刷机、不改硬件”的约束冲突。
- 本次未在仓库根目录找到可确认的 LICENSE 文件；在许可证明确前，不复制或移植其代码。

**选型：仅阅读和对照，不复用代码。**

### 4.6 CarWithin：iPhone 本机 Receiver 的探索路线

仓库：[CarWithin](https://github.com/shenming268/OpenCarPlay-LiveContainer)

README 说明其在同一台 iPhone 上启动和显示本机 CarPlay，并可输出到同一局域网的浏览器、仪表或实验性输出端；项目使用 iOS 私有接口，需侧载签名，系统升级可能影响兼容性。

价值：

- 研究 iPhone 本机 CarPlay 会话与显示链路。
- 研究浏览器/仪表输出协议预设和输出插件。
- 作为减少外置 Relay 设备的探索路线。

限制：

- 公开 README 明确使用 iOS 私有接口。
- 需要侧载签名和持续验证 iOS 版本兼容性。
- 浏览器输出仍不能绕开目标 SYNC+ 显示入口问题。
- 本次没有审计其全部 iOS 核心实现和身份资源来源，不能断言可直接集成到 linkCarplay。

**选型：保留为独立技术探索，不作为第一阶段交付依赖。**

## 5. 代码复用、自研和外部依赖决策表

| 模块 | 处理方式 | 依据/来源 | 备注 |
|---|---|---|---|
| Relay 生命周期、配置、诊断 | 优先复用/适配 | OpenXPlay-Relay | 优先沿用上游模块边界和锁定版本 |
| Android BLE GATT 车机握手 | 优先复用/适配 | OpenXPlay-Relay | 必须实车验证服务发现、特征值和握手响应 |
| Android Wi-Fi 接入与恢复 | 优先复用/适配 | OpenXPlay-Relay | 需评估 Android 版本、热点并发和 Wi-Fi 资源冲突 |
| Linux BLE/Wi-Fi 连接 | 优先复用/适配 | OpenXPlay-Relay + Stream Rust | 需匹配实际 Linux 发行版、BlueZ、NetworkManager 和网卡 |
| CarPlay Receiver | 优先复用，不先自研 | OpenXPlay-DiPlay / Relay | 不复用其不明授权状态的身份材料 |
| iAP2 / AirPlay 协议理解 | 交叉审计，不先自研 | AllPlay、OpenXPlay、DiPlay | 需要真机测试确认行为，协议文档不等于完整实现 |
| MFi-SAP 与 Apple 配件认证 | 外部合法身份依赖 | Apple MFi 资源；AllPlay/DiPlay 文档 | 必须解决合法身份和使用授权；不可自造或盗用身份 |
| MyLink/Clink 输出 | 优先复用/适配 | OpenXPlay-Stream | 主技术路线，但目标车型兼容仍未验证 |
| Projection Session / Output 抽象 | 沿用并适度适配 | OpenXPlay-Stream | 不建议重复设计一套平行协议模型 |
| 视频/音频中继与时钟同步 | 优先复用，缺口再自研 | OpenXPlay-Stream；WheelPlay 作为参考 | 不要在未测量前盲目增加转码 |
| 触控/UIBC 回传 | 优先复用/适配 | OpenXPlay-Stream | 以车机实际报告能力为准 |
| 诊断、日志、性能指标 | 参考 WheelPlay，补齐项目指标 | WheelPlay / OpenXPlay | 日志不得包含 MFi 私钥、Wi-Fi 密码等秘密 |
| SYNC+ 车型适配参数 | 必须自行实测和维护 | 目标车辆 | 不可从 Lincoln 品牌选择器推导车型兼容 |
| 车机固件/系统修改 | 明确不做 | 项目约束 | 不刷机、不安装 APK、不破解 |
| 车载硬件与供电 | 需外部设备 | Android 手机或 Linux Relay + Wi-Fi 适配器 | 需解决固定、供电、热管理和双无线链路 |
| 管理控制面 | 先沿用上游；必要时再自研 | OpenXPlay Admin Web | Java/Spring Boot 不进入实时媒体数据面 |

## 6. MFi 身份与认证边界

这是本项目必须单独管理的外部依赖，不应混在普通配置文件中。

1. CarPlay Receiver 需要处理 Apple 配件身份认证流程。AllPlay README 明确要求外部提供 EC P-256 私钥及 Apple 签发证书；OpenXPlay Relay README 也明确其构建不包含 MFi identity。
2. OpenXPlay Clink 输出中的 P-256 身份用于 MyLink/Clink 对端认证。它不是 Apple MFi 证书，也不能替代 CarPlay Receiver 所需身份。
3. DiPlay README 对公开固件恢复的实验性身份作了风险披露。该身份的来源、授权和未来可接受性未解决，**不作为 linkCarplay 的身份来源**。
4. 不提交任何证书/私钥到 Git；不在日志、Issue、诊断包和普通配置备份中暴露；本地存储需权限隔离。
5. 在身份合法来源未落实前，只能进行不依赖真实 MFi 认证的协议层单元测试/模拟测试；不能宣称真实 iPhone CarPlay 接收已具备正式可用条件。

本文件不提供绕过或伪造 MFi 身份的方法。

## 7. 许可证和代码来源审查

| 项目/组件 | 本次可确认的许可证信息 | 对 linkCarplay 的影响 |
|---|---|---|
| OpenXPlay-Relay | AGPL-3.0-only；部分源自 DiPlay/xcertplay 的 Rust CarPlay 协议 crate 为 GPL-3.0-only | 复用/修改/网络提供服务前，需按 AGPL/GPL 义务处理源码提供、NOTICE 和归属；保留 OpenXPlay 要求的归属提示 |
| OpenXPlay-Stream | AGPL-3.0-only | 需评估分发及网络服务场景下的源码义务、归属提示 |
| OpenXPlay-DiPlay | GPL-3.0；其 README 对实验性身份有单独披露 | 代码复用须遵守 GPL；身份材料不纳入 |
| AllPlay | GPL-3.0 | 合并/链接/分发前做 GPL 兼容性审查，并保留其第三方来源声明 |
| WheelPlay | GPL-3.0 | 不能把其代码作为宽松许可组件直接拷入闭源或不兼容项目 |
| CatPlay | 本次未确认仓库根目录许可证 | 未确认前不复制代码 |
| CarWithin | 本次未完成全仓库许可证和依赖审计 | 仅作行为/架构参考，暂不复制代码 |

**重要：** 本表是工程审计提示，不构成法律意见。真正决定代码复用范围前，应逐个检查目标文件的 SPDX 头、子目录 LICENSE、NOTICE、第三方依赖、生成文件和上游提交历史；不能只看仓库根目录徽章。若 linkCarplay 将来需要非 GPL/AGPL 许可的分发模式，应在移植前完成独立实现边界和法律评估。

## 8. 建议的实施顺序与准入条件

### P0-A：目标车机 MyLink 入口实证（最高优先级）

目标：证明目标 SYNC+ 能与 OpenXPlay MyLink 输出建立会话并显示测试画面。

工作项：

1. 获取目标车辆准确 SYNC+ 软件版本、配置和 MyLink/相关互联入口证据。
2. 先使用 OpenXPlay 官方 Relay/Stream 组合做最小连接实验，不先改写协议。
3. 记录 BLE 扫描/服务发现、握手结果、车机返回的 SSID/端口等信息（敏感字段脱敏）。
4. 记录 Wi-Fi 加入结果、RTSP 会话阶段、RTP 是否有数据、车机是否显示画面、触控是否回传。
5. 用日志和实车录像区分“BLE 成功”“Wi-Fi 成功”“协议会话成功”“画面显示成功”，不得把前一阶段成功当成最终兼容。

通过条件：目标车机实际显示由 Relay 输出的测试画面，并有可复现日志；触控和音频能力另行验收。

失败处理：若目标车机不提供对应入口或拒绝 MyLink 协议，暂停该输出路线；不要以修改原车机系统或刷机作为默认补救。

### P0-B：MFi 合法身份路径确认

目标：确认是否有项目可合法使用的 MFi 身份及对应技术/合规条件。

通过条件：身份来源、授权范围、证书/密钥格式、使用设备范围和部署方式均有明确凭据。没有通过前，不把真实 iPhone 接收作为可交付能力。

### P1：Receiver 端独立验证

在可控测试设备上验证 OpenXPlay Relay + DiPlay 的接收流程，记录 iAP2、MFi-SAP、AirPlay RTSP、媒体和触控阶段。AllPlay 用作协议对照；不要同时引入两套 Receiver 到第一版产品。

### P2：部署平台决策

在 Android Relay 与 Linux Relay 中选一个 MVP 平台：

- 先求最小验证成本：Android Relay 手机。
- 先求长期固定部署和接口控制：Linux Relay，但必须提前确认双 Wi-Fi/无线网络拓扑。

M1 Mac 保留为开发机，不作为最终车载部署承诺。

### P3：产品化与稳定性

只有 P0-A、P0-B、P1 全部通过后，再推进自动启动、断线恢复、音画同步、延迟、温度、功耗、长稳和用户配置界面。

## 9. 本阶段明确不做的工作

- 不重写 iAP2/AirPlay/MFi-SAP 协议栈。
- 不把 AllPlay、WheelPlay、CatPlay 的整套代码合并到项目。
- 不先开发 WebCodecs/浏览器输出主链路。
- 不开发车机 APK 或修改 SYNC+。
- 不尝试复用来源/授权状态未解决的 MFi 身份。
- 不以 BLE 配对、蓝牙音乐、Wi-Fi 连接或网页 WebSocket 成功作为 CarPlay 已实现的证据。

## 10. 最终技术选型

| 决策项 | 当前选择 | 状态 |
|---|---|---|
| 总体架构 | Receiver / Session / Media / Output 分层 | Accepted |
| 主参考项目 | OpenXPlay Relay + Stream | Accepted（作为主参考，不等于目标车兼容已通过） |
| CarPlay Receiver | OpenXPlay Relay 集成的 DiPlay 路径 | Proposed，受 MFi 身份闸门约束 |
| MyLink 输出 | OpenXPlay-Stream Clink 实现 | Proposed，受目标车实测闸门约束 |
| 协议交叉验证 | AllPlay | Accepted（仅研究/测试对照） |
| 媒体和诊断参考 | WheelPlay | Accepted（仅参考，不作为输出主线） |
| CatPlay | 不复用代码 | Rejected（当前约束/许可不明） |
| CarWithin | 独立探索，不进入 MVP | Deferred |
| 部署平台 | Android Relay 优先做验证，Linux 作为固定部署候选 | Proposed |
| MFi 身份 | 必须取得可合法使用的身份 | Blocked |
| 目标 SYNC+ MyLink 兼容 | 必须实车验证 | Blocked |

**阶段结论：** 技术架构方向已可选定，但项目尚不具备进入完整实现阶段的条件。下一项最有价值的工作是用 OpenXPlay 官方实现验证目标 SYNC+ 的 MyLink 显示入口，同时独立确认 MFi 身份合法来源。两项任一失败，都应重新评估项目可行性，而不是继续扩大代码量。
