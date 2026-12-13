# MVP-0：车机网页入口与局域网连接验证

## 目标

在不修改 SYNC+、不安装车机应用的前提下，先确认目标车机是否能访问外部网页，并能与外部设备建立双向 WebSocket 连接。

这不是 CarPlay 接收器，也不会让 iPhone 直接完成 Apple CarPlay 配对。它验证的是后续网页显示路线的必要前提。

## 运行环境

- 一台 Mac/Linux 电脑
- Python 3.10+
- 电脑与车机能够接入同一个局域网
- 目标车机具备可访问用户输入 URL 的浏览器（此项尚待实车确认）

## 启动

在仓库根目录执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

服务监听：

- HTTP：TCP 8080
- WebSocket：TCP 8765

查询 Mac 的局域网 IP：

```bash
ipconfig getifaddr en0
```

如果电脑当前使用的不是 en0，请在 macOS「系统设置 → 网络」中查看实际连接接口的 IP。

在车机浏览器打开：

```
http://电脑局域网IP:8080/
```

如果页面无法打开，先确认电脑和车机网络是否互通、电脑防火墙是否允许 TCP 8080。不要把蓝牙配对成功视为网页或视频通道可用。

## 验收步骤

1. 车机浏览器打开页面，记录是否成功。
2. 查看 WebCodecs 的 VideoDecoder 是否显示“支持”。
3. 点击“连接 WebSocket”，状态应显示“连接成功，双向通信正常”。
4. 日志应收到服务端欢迎消息和 echo 消息。
5. 点击触控测试区域，页面应显示 pointer 类型及坐标。
6. 连续运行 10 分钟，记录是否崩溃、退出或自动刷新。

## 结果记录

| 项目 | 结果 | 证据 |
|---|---|---|
| 车机能否打开 URL | 待实测 | 页面照片/视频 |
| VideoDecoder | 待实测 | 页面能力检测结果 |
| WebSocket 双向通信 | 待实测 | 页面日志及服务端日志 |
| 触控事件 | 待实测 | 页面触控日志 |
| 连续运行 10 分钟 | 待实测 | 观察记录 |

## 如何解释结果

- 页面打不开：网页输出路线暂时不成立；需要重新确认是否存在其他原厂显示入口。
- 页面能打开但 WebSocket 失败：先定位网络隔离、防火墙或浏览器限制。
- WebSocket 成功但 VideoDecoder 不支持：当前浏览器不满足预期的视频输出路径，需要评估 MSE 或其他合法显示入口。
- 上述项目通过：仅说明网页输出的基础条件具备，不等于 CarPlay 已连接，也不等于实时视频解码性能达标。

## 当前限制

本版本没有实现：

- Apple iAP2 / CarPlay 配件认证
- MFi 身份配置
- AirPlay CarPlay 音视频接收
- CarPlay UI 视频解码与渲染
- 车机触控到 iPhone 的 CarPlay 输入回传

这些能力必须在显示入口验证后再进入下一阶段。
