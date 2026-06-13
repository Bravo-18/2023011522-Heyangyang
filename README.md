# 计算机网络知识体系可视化系统

一个基于 Vue 3 + FastAPI 的计算机网络协议可视化学习平台，通过动态交互的方式展示 TCP、FTP、DNS 等协议的工作原理，以及完整的网络通信场景模拟。

## 项目结构

```
Heyangyang-2023011522/
├── frontend/                # Vue 3 前端项目
│   ├── src/
│   │   ├── api/             # API 接口模块
│   │   │   ├── tcp.js       # TCP 协议 API
│   │   │   ├── ftp.js       # FTP 协议 API
│   │   │   ├── dns.js       # DNS 协议 API
│   │   │   └── knowledge.js # 知识图谱 API
│   │   ├── router/          # 路由配置
│   │   ├── stores/          # Pinia 状态管理
│   │   ├── views/           # 页面组件
│   │   │   ├── HomeView.vue       # 首页
│   │   │   ├── TcpView.vue        # TCP 协议可视化
│   │   │   ├── FtpView.vue        # FTP 协议可视化
│   │   │   ├── DnsView.vue        # DNS 协议可视化
│   │   │   ├── NetworkView.vue    # 综合网络场景模拟
│   │   │   ├── KnowledgeBase.vue  # 知识图谱
│   │   │   └── LayerView.vue      # 各层详情组件
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   └── vite.config.js
│
├── backend/                 # FastAPI 后端项目
│   ├── main.py              # 主程序入口
│   ├── requirements.txt     # Python 依赖
│   ├── static/icons/        # 设备图标资源
│   ├── ftp_files/           # FTP 模拟文件目录
│   └── .env                 # 环境变量配置
│
└── README.md
```

## 技术栈

### 前端
- **Vue 3** - 渐进式 JavaScript 框架
- **Vite** - 下一代前端构建工具
- **Element Plus** - Vue 3 组件库
- **ECharts** - 数据可视化图表库
- **Pinia** - Vue 3 状态管理
- **Vue Router** - 路由管理
- **Axios** - HTTP 请求库

### 后端
- **FastAPI** - 高性能 Python Web 框架
- **SQLAlchemy** - Python ORM 框架
- **PyMySQL** - MySQL 数据库驱动
- **MySQL** - 关系型数据库
- **bcrypt** - 密码加密库

## 功能模块

### 1. TCP 协议可视化（20分）

展示 TCP 三次握手与四次挥手的完整过程：

- **拓扑图设计**：客户端-服务器双向拓扑，节点可拖动
- **协议流程**：正确展示 SYN、SYN+ACK、ACK 等报文传递
- **动态展示**：报文沿连线移动动画、节点状态高亮、状态机变化
- **交互功能**：建立连接、释放连接、自动播放、单步执行、重置
- **状态展示**：CLOSED → SYN-SENT → ESTABLISHED 等状态变化

### 2. FTP 协议可视化

展示 FTP 文件传输的完整流程：

- **控制连接**：建立控制通道（21端口）
- **用户认证**：USER/PASS 命令验证
- **数据连接**：PASV 模式建立数据通道
- **文件操作**：上传（STOR）、下载（RETR）、列表（LIST）
- **报文展示**：FTP 命令与响应码的可视化

### 3. DNS 协议可视化

展示 DNS 域名解析的递归查询过程：

- **拓扑结构**：本地DNS → 根DNS → 顶级DNS → 权威DNS
- **查询流程**：A记录查询的完整递归过程
- **报文展示**：DNS请求与响应报文结构
- **交互功能**：输入域名、单步执行、自动播放

### 4. 综合网络场景模拟（20分）

模拟 H1 主机访问 www.abc.com 的完整通信过程：

- **通信步骤拆解**（8步）：
  1. ARP请求（获取网关MAC）
  2. ARP响应
  3. DNS请求（域名解析）
  4. DNS响应
  5. TCP SYN（建立连接）
  6. TCP SYN+ACK
  7. TCP ACK
  8. HTTP请求

- **关键信息展示**：
  - MAC地址、IP地址
  - 广播/单播类型
  - 协议类型

- **动态表格更新**：
  - H1 的 ARP 表
  - 交换机 S 的交换表

- **路径高亮**：拓扑图中实时高亮通信路径

### 5. 知识图谱（15分）

计算机网络五层模型的知识体系展示：

- **五层模型**：应用层、传输层、网络层、数据链路层、物理层
- **知识图谱**：ECharts 力导向图可视化
- **数据库存储**：MySQL 存储知识点数据
- **CRUD功能**：知识点的增删改查
- **模糊查询**：支持关键词搜索
- **详情展示**：点击节点查看详细信息

## 环境要求

### 前端
- Node.js >= 20.19.0 或 >= 22.12.0
- npm 或 pnpm

### 后端
- Python >= 3.12
- MySQL >= 5.7

## 安装与运行

### 1. 克隆项目

```bash
git clone <repository-url>
cd Heyangyang-2023011522
```

### 2. 后端配置

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（修改 .env 文件）
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=ftp_db
FTP_FILES_DIR=./ftp_files

# 启动后端服务
python main.py
```

后端服务将在 `http://localhost:8000` 运行。

### 3. 前端配置

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务将在 `http://localhost:5173` 运行。

### 4. 访问应用

打开浏览器访问 `http://localhost:5173`

## API 接口

### TCP 协议

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/tcp/state` | GET | 获取当前TCP状态 |
| `/api/tcp/handshake` | POST | 执行三次握手 |
| `/api/tcp/teardown` | POST | 执行四次挥手 |
| `/api/tcp/reset` | POST | 重置TCP状态 |

### FTP 协议

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/ftp/state` | GET | 获取FTP会话状态 |
| `/api/ftp/connect` | POST | 建立控制连接 |
| `/api/ftp/login` | POST | 用户认证 |
| `/api/ftp/pasv` | POST | 进入被动模式 |
| `/api/ftp/list` | GET | 获取文件列表 |
| `/api/ftp/upload` | POST | 上传文件 |
| `/api/ftp/download` | GET | 下载文件 |
| `/api/ftp/disconnect` | POST | 断开连接 |

### 知识图谱

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/knowledge/items` | GET | 获取所有知识点 |
| `/api/knowledge/graph` | GET | 获取图谱数据 |
| `/api/knowledge/add` | POST | 添加知识点 |
| `/api/knowledge/update` | PUT | 更新知识点 |
| `/api/knowledge/delete` | DELETE | 删除知识点 |
| `/api/knowledge/search` | GET | 搜索知识点 |

## 页面路由

| 路径 | 页面 | 说明 |
|------|------|------|
| `/home` | HomeView | 首页，模块入口 |
| `/tcp` | TcpView | TCP协议可视化 |
| `/ftp` | FtpView | FTP协议可视化 |
| `/dns` | DnsView | DNS协议可视化 |
| `/network` | NetworkView | 综合网络场景模拟 |
| `/knowledge` | KnowledgeBase | 知识图谱 |

## 项目亮点

1. **完整的协议可视化**：TCP、FTP、DNS三个协议页面，动态展示报文传递过程
2. **真实的网络场景模拟**：完整模拟H1访问Web服务器的8步通信过程
3. **交互式学习体验**：支持自动播放、单步执行、暂停、重置等操作
4. **知识图谱可视化**：ECharts力导向图展示五层模型知识体系
5. **数据库持久化**：MySQL存储知识点，支持完整CRUD操作

## 开发命令

### 前端

```bash
npm run dev      # 启动开发服务器
npm run build    # 构建生产版本
npm run preview  # 预览生产版本
npm run lint     # 代码检查
npm run format   # 代码格式化
```

### 后端

```bash
python main.py   # 启动后端服务
```

## 数据库初始化

后端启动时会自动：
1. 创建 `ftp_db` 数据库（如果不存在）
2. 创建必要的表结构
3. 初始化知识图谱数据（30+知识点）

## 页面截图

### 首页
![首页](docs/screenshots/home.png)

### TCP 协议可视化
![TCP协议](docs/screenshots/tcp.png)

### FTP 协议可视化
![FTP协议](docs/screenshots/ftp.png)

### 综合网络场景模拟
![网络场景](docs/screenshots/network.png)

### 知识图谱
![知识图谱](docs/screenshots/knowledge1.png)
![知识图谱](docs/screenshots/knowledge2.png)

## 数据库建表脚本

数据库初始化由后端自动完成，以下是核心表结构：

### 知识点表 (knowledge_items)
```sql
CREATE TABLE IF NOT EXISTS knowledge_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    layer VARCHAR(50),
    description TEXT,
    references TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### FTP用户表 (ftp_users)
```sql
CREATE TABLE IF NOT EXISTS ftp_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### FTP文件表 (ftp_files)
```sql
CREATE TABLE IF NOT EXISTS ftp_files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    upload_user VARCHAR(50) NOT NULL,
    upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    file_path TEXT NOT NULL,
    file_size INT DEFAULT 0
);
```

## 目录结构补充

```
Heyangyang-2023011522/
├── docs/
│   └── screenshots/          # 页面截图目录
│       ├── home.png
│       ├── tcp.png
│       ├── ftp.png
│       ├── dns.png
│       ├── network.png
│       └── knowledge.png
├── sql/
│   └── init.sql              # 数据库初始化脚本
└── ...
```

## 作者

Heyangyang

## 许可证

MIT License