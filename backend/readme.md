# 后端 API

## 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

## 启动服务

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## DNS 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/dns/resolve` | 解析域名，返回步骤与缓存 |
| GET  | `/api/dns/cache`   | 获取当前缓存表 |
| POST | `/api/dns/reset`   | 重置缓存到初始状态 |

初始缓存：`google.com → 8.8.8.8 (TTL 300s)`

## TCP 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET  | `/api/tcp/state`     | 获取当前连接状态 |
| POST | `/api/tcp/handshake` | 三次握手建立连接 |
| POST | `/api/tcp/teardown`  | 四次挥手释放连接 |
| POST | `/api/tcp/reset`     | 重置到 CLOSED / LISTEN |



我们已经在 Vue3 中实现了 TCP 三次握手与四次挥手的基础页面（TcpView.vue）。现在需要增加以下增强功能：
一、报文细节深度展示
呈现方式：在每次报文传递时，除了显示 SYN、ACK 等标志位，还展示 序号（seq）、确认号（ack）、窗口大小（win）、MSS 等关键字段。
实现方式：在步骤时间线中，为每个报文增加一个“详情”按钮，点击后弹出对话框，展示该报文的完整字段：序号、确认号、窗口大小、标志位（SYN/ACK/FIN）、MSS 等。这些数据可以前端模拟生成（依据步骤编号生成合理数值）。
可以让用户真正理解 TCP 可靠传输的参数，而不仅仅是标志位。
二、TCP 状态机动画联动
呈现方式：在页面右侧或底部增加一个 TCP 状态机图（使用 ECharts 的 Graph 或 SVG），并根据当前步骤高亮客户端和服务器的状态节点。状态机图要包含主要状态：CLOSED, LISTEN, SYN_SENT, SYN_RCVD, ESTABLISHED, FIN_WAIT_1, FIN_WAIT_2, CLOSE_WAIT, LAST_ACK, TIME_WAIT。
例子：客户端从 CLOSED → SYN_SENT → ESTABLISHED 时，状态图中 CLOSED 节点闪烁后变灰，指向 SYN_SENT 的箭头高亮，依次类推。
将抽象的状态机可视化，帮助理解状态迁移条件。
三、错误模拟与故障注入
呈现方式：增加一个“模拟故障”下拉菜单，例如：
模拟 SYN 丢包：第一步发送 SYN 后无响应，超时重传（展示重传过程）。
模拟 ACK 丢失：第三步 ACK 丢失，服务器端未收到，展示状态卡在 SYN-RCVD。
模拟 FIN 丢失：四次挥手中某一 FIN 未收到，展示超时关闭。
体现网络的不确定性，展示 TCP 的可靠机制（重传、超时）。