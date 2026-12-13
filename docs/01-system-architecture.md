# LinkCarPlay 系统架构（初稿）

> 本文定义目标架构和待验证边界，不代表所有模块已经实现。具体技术选型以 P0/P1 审计结果为准。

## 1. 架构目标

将 CarPlay 接收能力与车机显示能力解耦，避免把某个开源项目、操作系统或输出协议固化为系统前提。

核心分层：

1. Receiver Adapter：负责与 iPhone 建立 CarPlay 会话。
2. Session Core：管理设备、会话、状态和生命周期。
3. Media Pipeline：处理视频、音频、时钟和媒体数据。
4. Input Pipeline：处理触控、按键及输入事件。
5. Output Adapter：将媒体和输入能力适配到具体显示入口。
6. Management & Diagnostics：负责配置、日志、状态和诊断。

## 2. 逻辑架构

```mermaid
flowchart LR
    Phone[iPhone]
    Receiver[CarPlay Receiver Adapter]
    Session[Session Core]
    Media[Media Pipeline]
    Input[Input Pipeline]
    Output[Output Adapter]
    HeadUnit[Lincoln SYNC+]
    Admin[Management & Diagnostics]

    Phone <-->|Bluetooth / iAP2 / Wi-Fi| Receiver
    Receiver <--> Session
    Session <--> Media
    Session <--> Input
    Media --> Output
    Output <-->|仅限已验证入口| HeadUnit
    HeadUnit -->|Touch / Key（若入口支持）| Output
    Admin <--> Session
    Admin <--> Output
```

## 3. 候选部署路线

### 路线 A：外置 Linux Relay

```mermaid
flowchart LR
    iPhone[iPhone] <-->|CarPlay session| Relay[Linux Receiver / Relay]
    Relay --> Stream[Stream / Media Pipeline]
    Stream --> Adapter[Output Adapter]
    Adapter --> HU[SYNC+ 已验证显示入口]
```

候选参考：OpenXPlay-Relay、OpenXPlay-Stream。

优点：

- 接收端与输出端解耦。
- Linux 设备适合长期运行和系统级诊断。
- 媒体处理和硬件加速有更大的部署控制空间。

待验证：

- Receiver 实现完整度和平台依赖。
- 合法 MFi 身份要求。
- 外置设备与目标车机之间的物理/网络连接。
- 目标车机是否接受对应输出协议。

### 路线 B：iPhone 本机 Receiver

```mermaid
flowchart LR
    HU[SYNC+ 已验证显示入口] <-->|Web / CarLink / CarLife 等| iOSOutput[iPhone Output Adapter]
    iOSOutput <--> Receiver[iPhone Native Receiver]
    PhoneUI[CarPlay session] <--> Receiver
```

候选参考：OpenCarPlay-LiveContainer。

优点：

- 有机会减少外置计算设备。
- 可以研究 iPhone 本机接收和直接输出。

待验证：

- iOS 私有 API 和系统版本兼容性。
- App 安装、签名和后台运行限制。
- MFi 身份及配件通信要求。
- 输出方式是否与目标车机兼容。

## 4. 核心接口草案

以下为概念接口，后续根据源码审计和 P1 验证确定语言及具体类型。

### Receiver Adapter

职责：

- 发现和配对设备。
- 建立、维护和关闭 CarPlay 会话。
- 输出媒体数据和会话事件。
- 接收来自显示端的输入事件。

### Session Core

建议统一管理：

- sessionId
- deviceId
- connectionState
- receiverState
- outputState
- capabilities
- timestamps
- errorCode

### Media Pipeline

职责：

- 视频帧接入和格式描述。
- 音频流接入和格式描述。
- 时间戳、时钟和同步。
- 必要时解码、转码和硬件加速。
- 背压、丢帧和资源释放。

### Output Adapter

每个输出适配器声明：

- 支持的视频格式。
- 支持的音频格式。
- 输入事件能力。
- 传输协议。
- 浏览器/车机侧前置条件。
- 连接、断开和恢复行为。

## 5. 重要架构约束

1. Receiver 不直接依赖某个车机品牌的输出协议。
2. Media Pipeline 不假定所有输出端都支持 H.264/H.265 或硬件解码。
3. Output Adapter 必须声明能力，不能把触控、旋钮或音频回传视为默认能力。
4. 不把 WebCodecs、MSE 或 WebSocket 的存在等同于目标车机浏览器支持。
5. 不将 USB、蓝牙或 Wi-Fi 连接能力等同于视频显示能力。
6. MFi 证书、私钥等敏感材料不得提交到 Git 仓库，不得写入日志。
7. 引入上游代码前必须完成许可证和 NOTICE 审查。

## 6. 初步技术栈假设

| 层 | 候选技术 | 选型状态 |
|---|---|---|
| Receiver / 协议 | Rust、上游 OpenXPlay crates | 待审计 |
| Media Pipeline | Rust、FFmpeg 或平台媒体 API | 待验证 |
| Web Output | TypeScript、WebSocket、WebCodecs | 依赖车机浏览器能力 |
| 配置 | TOML / JSON | 待定 |
| 诊断 | 结构化日志、状态接口 | 待定 |
| 管理界面 | Web UI | 待定 |

Java/Spring Boot 不作为实时音视频数据面的首选实现；如后续需要设备管理 API，可单独评估，不应让控制面阻塞媒体数据面。

## 7. 当前未决事项

- SYNC+ 的准确软件版本和可用显示入口。
- 浏览器内核、WebCodecs、MSE 和 WebSocket 支持情况。
- MyLife/MyLink 的实际协议及目标车型兼容性。
- CarLink/CarLife 的接收端要求。
- 外置设备是否可通过现有车机入口完成显示。
- OpenXPlay Receiver 的协议实现程度。
- MFi 身份材料的合法获取和部署方式。
- 两条候选路线的实际性能和系统兼容性。
