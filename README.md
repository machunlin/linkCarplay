# LinkCarPlay

面向原厂不支持 Apple CarPlay 的车机，探索通过外部软件系统实现 iPhone CarPlay 接入与显示的开源项目。

## 当前目标车辆

- 车型：2022 款林肯冒险家（中国大陆版）
- 原车系统：SYNC+
- 目标：优先实现 iPhone Apple CarPlay
- 核心约束：不刷机、不破解、不安装 APK、不修改原厂车机系统、不改造原车线路、不接入或干预 CAN 总线
- 优先级：先验证原厂车机是否存在可用显示入口，再决定接收端和中继方案

## 项目原则

1. **显示入口优先**：CarPlay 接收端能够运行，不代表原厂屏幕能够显示。
2. **证据驱动**：区分已验证事实、代码实现、合理推断和待实车验证事项。
3. **模块化**：接收、会话、媒体处理、输出适配和诊断分层。
4. **合规优先**：尊重 Apple MFi/配件身份要求及各上游项目许可证，不使用未经授权的身份材料。
5. **渐进验证**：每个阶段设置准入条件，未通过不得跳过进入后续阶段。

## 候选技术参考

- [OpenXPlay](https://github.com/OpenXPlay/OpenXPlay)：CarPlay Relay、Stream 和输出适配架构参考。
- [OpenCarPlay-LiveContainer](https://github.com/shenming268/OpenCarPlay-LiveContainer)：iPhone 本机接收及输出链路参考。

以上项目仅作为技术研究对象，不代表已经验证兼容目标车辆。

## 当前状态

项目处于 **P0：原厂车机显示入口核查 + 开源项目源码审计** 阶段。

当前尚无可靠证据证明目标 SYNC+ 具备可用的浏览器、MyLife/MyLink、CarLink、CarLife 或其他视频显示入口。因此，暂不承诺能够在不修改原厂车机的条件下实现屏幕显示。

## 文档

- [项目路线图](docs/00-roadmap.md)
- [系统架构设计](docs/01-system-architecture.md)
- [技术选型与开源源码审计](docs/audits/technical-selection.md)
- [技术决策记录](docs/decisions/README.md)

## 阶段概览

| 阶段 | 目标 | 准入条件 |
|---|---|---|
| P0 | 车机显示入口核查、开源源码审计 | 至少找到一种符合约束且可实车验证的显示入口 |
| P1 | CarPlay Receiver 技术验证 | 接收链路、身份要求和运行平台可行 |
| P2 | 媒体中继核心 | 视频、音频、输入事件链路可独立验证 |
| P3 | 车机输出适配 | P0 的显示入口已实测通过 |
| P4 | 车载部署与稳定性 | 连续运行、重连、延迟和安全性达到验收标准 |

## 非目标

- 不开发或修改林肯原厂 SYNC+ 固件。
- 不通过漏洞、越权方式安装车机应用。
- 不逆向或仿冒商业 CarPlay 盒子的专有身份。
- 不将蓝牙电话/音乐、USB 文件传输或 Wi-Fi 连接误认为视频显示能力。
