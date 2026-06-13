-- 数据库初始化脚本
-- 适用 MySQL 5.7+

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS ftp_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE ftp_db;

-- 创建知识点表
CREATE TABLE IF NOT EXISTS knowledge_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '知识点名称',
    category VARCHAR(50) NOT NULL COMMENT '分类：root/layer/protocol/device/concept',
    layer VARCHAR(50) COMMENT '所属层次：应用层/传输层/网络层/数据链路层/物理层',
    description TEXT COMMENT '知识点描述',
    references TEXT COMMENT '参考资料链接（JSON格式）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识点表';

-- 创建FTP用户表
CREATE TABLE IF NOT EXISTS ftp_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希值',
    email VARCHAR(100) COMMENT '邮箱',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='FTP用户表';

-- 创建FTP文件表
CREATE TABLE IF NOT EXISTS ftp_files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL COMMENT '文件名',
    upload_user VARCHAR(50) NOT NULL COMMENT '上传用户',
    upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    file_path TEXT NOT NULL COMMENT '文件路径',
    file_size INT DEFAULT 0 COMMENT '文件大小（字节）'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='FTP文件表';

-- 插入初始化知识点数据
INSERT INTO knowledge_items (name, category, layer, description, references) VALUES
('计算机网络', 'root', NULL, '计算机网络是指将地理位置不同的具有独立功能的多台计算机及其外部设备，通过通信线路连接起来，在网络操作系统、网络管理软件及网络通信协议的管理和协调下，实现资源共享和信息传递的计算机系统。', '["https://zh.wikipedia.org/wiki/%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C"]'),
('应用层', 'layer', '应用层', '应用层是OSI模型的最高层，为应用程序提供网络服务接口。', '["https://zh.wikipedia.org/wiki/%E5%BA%94%E7%94%A8%E5%B1%82"]'),
('传输层', 'layer', '传输层', '传输层负责在源主机和目的主机的应用程序之间提供端到端的通信服务。', '["https://zh.wikipedia.org/wiki/%E4%BC%A0%E8%BE%93%E5%B1%82"]'),
('网络层', 'layer', '网络层', '网络层负责对分组进行路由选择，使分组能够通过通信子网到达目的主机。', '["https://zh.wikipedia.org/wiki/%E7%BD%91%E7%BB%9C%E5%B1%82"]'),
('数据链路层', 'layer', '数据链路层', '数据链路层负责将物理层收到的信号组成帧，并进行差错检测和纠正。', '["https://zh.wikipedia.org/wiki/%E6%95%B0%E6%8D%AE%E9%93%BE%E8%B7%AF%E5%B1%82"]'),
('物理层', 'layer', '物理层', '物理层负责处理物理介质上的信号传输，定义了电气、机械、功能和过程特性。', '["https://zh.wikipedia.org/wiki/%E7%89%A9%E7%90%86%E5%B1%82"]'),
('TCP', 'protocol', '传输层', '传输控制协议（TCP）是一种面向连接的、可靠的、基于字节流的传输层通信协议。', '["https://zh.wikipedia.org/wiki/%E4%BC%A0%E8%BE%93%E6%8E%A7%E5%88%B6%E5%8D%8F%E8%AE%AE"]'),
('UDP', 'protocol', '传输层', '用户数据报协议（UDP）是一种无连接的传输层协议，提供不可靠的数据传输服务。', '["https://zh.wikipedia.org/wiki/%E7%94%A8%E6%88%B7%E6%95%B0%E6%8D%AE%E6%8A%A5%E5%8D%8F%E8%AE%AE"]'),
('IP', 'protocol', '网络层', '网际协议（IP）是网络层的核心协议，负责将数据包从源主机路由到目的主机。', '["https://zh.wikipedia.org/wiki/%E7%BD%91%E9%99%85%E5%8D%8F%E8%AE%AE"]'),
('ARP', 'protocol', '数据链路层', '地址解析协议（ARP）用于将IP地址转换为MAC地址。', '["https://zh.wikipedia.org/wiki/%E5%9C%B0%E5%9D%80%E8%A7%A3%E6%9E%90%E5%8D%8F%E8%AE%AE"]'),
('HTTP', 'protocol', '应用层', '超文本传输协议（HTTP）是用于传输超媒体文档（如HTML）的应用层协议。', '["https://zh.wikipedia.org/wiki/%E8%B6%85%E6%96%87%E6%9C%AC%E4%BC%A0%E8%BE%93%E5%8D%8F%E8%AE%AE"]'),
('FTP', 'protocol', '应用层', '文件传输协议（FTP）是用于在网络上进行文件传输的标准协议。', '["https://zh.wikipedia.org/wiki/%E6%96%87%E4%BB%B6%E4%BC%A0%E8%BE%93%E5%8D%8F%E8%AE%AE"]'),
('DNS', 'protocol', '应用层', '域名系统（DNS）是用于将域名转换为IP地址的分布式数据库系统。', '["https://zh.wikipedia.org/wiki/%E5%9F%9F%E5%90%8D%E7%B3%BB%E7%BB%9F"]'),
('路由器', 'device', '网络层', '路由器是一种网络设备，用于在不同网络之间转发数据包。', '["https://zh.wikipedia.org/wiki/%E8%B7%AF%E7%94%B1%E5%99%A8"]'),
('交换机', 'device', '数据链路层', '交换机是一种网络设备，用于在局域网内转发数据帧。', '["https://zh.wikipedia.org/wiki/%E4%BA%A4%E6%8D%A2%E6%9C%BA"]'),
('集线器', 'device', '物理层', '集线器是一种物理层设备，用于连接多个网络设备。', '["https://zh.wikipedia.org/wiki/%E6%94%B6%E9%9B%86%E5%99%A8"]'),
('TCP三次握手', 'concept', '传输层', 'TCP三次握手是建立TCP连接的过程，通过三次报文交换确保双方都具备发送和接收数据的能力。', '["https://zh.wikipedia.org/wiki/TCP%E4%B8%89%E6%AC%A1%E6%8F%A1%E6%89%8B"]'),
('TCP四次挥手', 'concept', '传输层', 'TCP四次挥手是释放TCP连接的过程，通过四次报文交换确保双方都完成数据传输。', '["https://zh.wikipedia.org/wiki/TCP%E5%9B%9B%E6%AC%A1%E6%8C%A5%E6%89%8B"]'),
('端口号', 'concept', '传输层', '端口号用于标识同一台主机上的不同应用程序，范围为0-65535。', '["https://zh.wikipedia.org/wiki/%E7%AB%AF%E5%8F%A3%E5%8F%B7"]'),
('IP地址', 'concept', '网络层', 'IP地址是分配给网络中设备的32位（IPv4）或128位（IPv6）标识符。', '["https://zh.wikipedia.org/wiki/IP%E5%9C%B0%E5%9D%80"]'),
('MAC地址', 'concept', '数据链路层', 'MAC地址是网络接口卡的物理地址，用于局域网内的设备识别。', '["https://zh.wikipedia.org/wiki/MAC%E5%9C%B0%E5%9D%80"]'),
('帧', 'concept', '数据链路层', '帧是数据链路层的协议数据单元，包含帧头、数据和帧尾。', '["https://zh.wikipedia.org/wiki/%E6%A0%85_(%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C)"]'),
('数据包', 'concept', '网络层', '数据包是网络层的协议数据单元，包含IP头和传输层数据。', '["https://zh.wikipedia.org/wiki/%E6%95%B0%E6%8D%AE%E5%8C%85"]'),
('报文段', 'concept', '传输层', '报文段是TCP协议的数据单元，包含TCP头和应用层数据。', '["https://zh.wikipedia.org/wiki/%E6%8A%A5%E6%96%87%E6%AE%B5"]'),
('DNS递归查询', 'concept', '应用层', 'DNS递归查询是指DNS服务器代替客户端查询，直到获取最终结果的查询方式。', '["https://zh.wikipedia.org/wiki/DNS%E9%80%92%E5%BD%92%E6%9F%A5%E8%AF%A2"]'),
('FTP主动模式', 'concept', '应用层', 'FTP主动模式下，服务器主动发起数据连接到客户端指定的端口。', '["https://zh.wikipedia.org/wiki/FTP#%E4%B8%BB%E5%8A%A8%E6%A8%A1%E5%BC%8F"]'),
('FTP被动模式', 'concept', '应用层', 'FTP被动模式下，服务器监听一个端口，客户端主动发起数据连接。', '["https://zh.wikipedia.org/wiki/FTP#%E8%A2%AB%E5%8A%A8%E6%A8%A1%E5%BC%8F"]'),
('SYN', 'concept', '传输层', 'SYN是TCP报文的一种控制位，用于同步序列号，建立连接时使用。', '["https://zh.wikipedia.org/wiki/Transmission_Control_Protocol#TCP_segment_structure"]'),
('ACK', 'concept', '传输层', 'ACK是TCP报文的一种控制位，用于确认已收到的数据。', '["https://zh.wikipedia.org/wiki/Transmission_Control_Protocol#TCP_segment_structure"]'),
('FIN', 'concept', '传输层', 'FIN是TCP报文的一种控制位，用于请求关闭连接。', '["https://zh.wikipedia.org/wiki/Transmission_Control_Protocol#TCP_segment_structure"]');

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_knowledge_name ON knowledge_items(name);
CREATE INDEX IF NOT EXISTS idx_knowledge_category ON knowledge_items(category);
CREATE INDEX IF NOT EXISTS idx_knowledge_layer ON knowledge_items(layer);
CREATE INDEX IF NOT EXISTS idx_ftp_users_username ON ftp_users(username);

-- 查询验证
SELECT COUNT(*) AS total_items FROM knowledge_items;
SELECT COUNT(*) AS total_users FROM ftp_users;
SELECT COUNT(*) AS total_files FROM ftp_files;