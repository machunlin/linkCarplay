# 技术决策记录（ADR）

本目录记录影响项目范围、架构、依赖和长期维护的关键决策。

建议每项决策单独创建文件，采用以下状态：

- Proposed：提议中
- Accepted：已采纳
- Rejected：已否决
- Superseded：已被后续决策替代

## 决策索引

| 编号 | 主题 | 状态 |
|---|---|---|
| ADR-0001 | 显示入口优先于 Receiver 开发 | Accepted |
| ADR-0002 | Receiver 与 Output Adapter 解耦 | Proposed |

## ADR-0001：显示入口优先于 Receiver 开发

**状态：Accepted**

背景：CarPlay Receiver 负责接收 iPhone 会话和媒体，但目标车机必须存在能够呈现媒体的显示入口。

决策：P0 阶段优先核查 SYNC+ 的显示入口。没有可验证入口前，不启动完整车载输出开发，不承诺最终可落地。

后果：项目早期工作以车机能力取证、源码审计和可行性验证为主。

## ADR-0002：Receiver 与 Output Adapter 解耦

**状态：Proposed**

背景：Linux Relay 与 iPhone 本机 Receiver 的运行平台不同，车机输出入口也可能存在多种实现。

提议：通过统一会话和媒体模型隔离 Receiver、Media Pipeline 与 Output Adapter。

待确认：接口细节和运行时边界以 P1 源码审计及原型验证为准。
