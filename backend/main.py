"""FTP 文件传输可视化系统 API — FastAPI 后端"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

# 配置日志格式
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
import bcrypt
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine, Column, Integer, String, DateTime, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# 加载环境变量
load_dotenv()

# 数据库配置
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")
DB_NAME = os.getenv("DB_NAME", "ftp_db")
FTP_FILES_DIR = Path(os.getenv("FTP_FILES_DIR", "./ftp_files"))

# 确保文件目录存在
FTP_FILES_DIR.mkdir(parents=True, exist_ok=True)

# 数据库连接字符串（先不指定数据库，用于创建数据库）
DATABASE_URL_NO_DB = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/"
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# 创建数据库引擎
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建 Base
Base = declarative_base()

# 定义 ORM 模型
class FTPUser(Base):
    __tablename__ = "ftp_users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class FTPFile(Base):
    __tablename__ = "ftp_files"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    upload_user = Column(String(50), nullable=False)
    upload_time = Column(DateTime, default=datetime.now)
    file_path = Column(Text, nullable=False)
    file_size = Column(Integer, default=0)


# 知识图谱节点模型
class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)  # root, layer, protocol, device, concept
    layer = Column(String(50), nullable=True)  # 应用层, 传输层, 网络层, 数据链路层, 物理层
    description = Column(Text, nullable=True)
    references = Column(Text, nullable=True)  # 参考资料链接，JSON格式


def init_knowledge_data(db: Session):
    """初始化知识图谱数据"""
    if db.query(KnowledgeItem).first():
        return
    
    knowledge_data = [
        # 根节点
        {"name": "计算机网络", "category": "root", "layer": None, 
         "description": "计算机网络是指将地理位置不同的具有独立功能的多台计算机及其外部设备，通过通信线路连接起来，在网络操作系统、网络管理软件及网络通信协议的管理和协调下，实现资源共享和信息传递的计算机系统。",
         "references": '["https://zh.wikipedia.org/wiki/%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C"]'},
        
        # 五层节点
        {"name": "应用层", "category": "layer", "layer": "应用层",
         "description": "应用层是OSI模型的最高层，为应用程序提供网络服务。它直接为应用程序提供各种网络服务，如文件传输、电子邮件、远程登录等。",
         "references": '["https://zh.wikipedia.org/wiki/%E5%BA%94%E7%94%A8%E5%B1%82"]'},
        {"name": "传输层", "category": "layer", "layer": "传输层",
         "description": "传输层负责在源主机和目的主机的应用程序之间提供端到端的通信服务，确保数据可靠、有序地传输。",
         "references": '["https://zh.wikipedia.org/wiki/%E4%BC%A0%E8%BE%93%E5%B1%82"]'},
        {"name": "网络层", "category": "layer", "layer": "网络层",
         "description": "网络层负责对分组进行路由选择，使分组能够通过通信子网到达目的主机。",
         "references": '["https://zh.wikipedia.org/wiki/%E7%BD%91%E7%BB%9C%E5%B1%82"]'},
        {"name": "数据链路层", "category": "layer", "layer": "数据链路层",
         "description": "数据链路层负责将物理层接收到的比特流组成帧，并进行差错检测和纠正，确保数据在相邻节点间的可靠传输。",
         "references": '["https://zh.wikipedia.org/wiki/%E6%95%B0%E6%8D%AE%E9%93%BE%E8%B7%AF%E5%B1%82"]'},
        {"name": "物理层", "category": "layer", "layer": "物理层",
         "description": "物理层负责处理物理介质上的信号传输，定义了传输介质的物理特性、信号编码方式等。",
         "references": '["https://zh.wikipedia.org/wiki/%E7%89%A9%E7%90%86%E5%B1%82"]'},
        
        # 应用层协议
        {"name": "HTTP", "category": "protocol", "layer": "应用层",
         "description": "超文本传输协议(HTTP)是一个用于传输超媒体文档(如HTML)的应用层协议。它是万维网的数据通信的基础。",
         "references": '["https://zh.wikipedia.org/wiki/HTTP"]'},
        {"name": "HTTPS", "category": "protocol", "layer": "应用层",
         "description": "HTTPS是HTTP的安全版本，通过SSL/TLS协议对数据进行加密传输，确保通信安全。",
         "references": '["https://zh.wikipedia.org/wiki/HTTPS"]'},
        {"name": "FTP", "category": "protocol", "layer": "应用层",
         "description": "文件传输协议(FTP)用于在网络上进行文件传输，支持文件上传和下载操作。",
         "references": '["https://zh.wikipedia.org/wiki/FTP"]'},
        {"name": "SMTP", "category": "protocol", "layer": "应用层",
         "description": "简单邮件传输协议(SMTP)用于发送电子邮件，负责邮件从客户端到邮件服务器的传输。",
         "references": '["https://zh.wikipedia.org/wiki/SMTP"]'},
        {"name": "DNS", "category": "protocol", "layer": "应用层",
         "description": "域名系统(DNS)将域名转换为IP地址，使得用户可以使用易于记忆的域名访问互联网资源。",
         "references": '["https://zh.wikipedia.org/wiki/DNS"]'},
        
        # 传输层协议
        {"name": "TCP", "category": "protocol", "layer": "传输层",
         "description": "传输控制协议(TCP)是一种面向连接的、可靠的传输协议，提供数据的有序、无差错传输。",
         "references": '["https://zh.wikipedia.org/wiki/TCP"]'},
        {"name": "UDP", "category": "protocol", "layer": "传输层",
         "description": "用户数据报协议(UDP)是一种无连接的、不可靠的传输协议，适用于对实时性要求较高的应用。",
         "references": '["https://zh.wikipedia.org/wiki/UDP"]'},
        {"name": "Socket", "category": "concept", "layer": "传输层",
         "description": "Socket是网络编程的接口，提供了应用程序与网络协议栈之间的接口，实现进程间的网络通信。",
         "references": '["https://zh.wikipedia.org/wiki/Socket"]'},
        {"name": "端口号", "category": "concept", "layer": "传输层",
         "description": "端口号用于标识同一台主机上不同的应用程序，范围从0到65535，其中0-1023为知名端口。",
         "references": '["https://zh.wikipedia.org/wiki/%E7%AB%AF%E5%8F%A3%E5%8F%B7"]'},
        
        # 网络层协议和设备
        {"name": "IP", "category": "protocol", "layer": "网络层",
         "description": "网际协议(IP)负责对分组进行路由选择和转发，是互联网的核心协议。",
         "references": '["https://zh.wikipedia.org/wiki/IP%E5%8D%8F%E8%AE%AE"]'},
        {"name": "ICMP", "category": "protocol", "layer": "网络层",
         "description": "互联网控制消息协议(ICMP)用于在IP主机、路由器之间传递控制消息，如错误报告和状态查询。",
         "references": '["https://zh.wikipedia.org/wiki/ICMP"]'},
        {"name": "ARP", "category": "protocol", "layer": "网络层",
         "description": "地址解析协议(ARP)将IP地址转换为MAC地址，实现局域网内的通信。",
         "references": '["https://zh.wikipedia.org/wiki/ARP"]'},
        {"name": "路由器", "category": "device", "layer": "网络层",
         "description": "路由器是一种网络设备，用于连接不同的网络，并根据IP地址进行数据包的路由转发。",
         "references": '["https://zh.wikipedia.org/wiki/%E8%B7%AF%E7%94%B1%E5%99%A8"]'},
        {"name": "路由表", "category": "concept", "layer": "网络层",
         "description": "路由表是路由器中存储的路由信息表，包含了到达不同网络的最佳路径信息。",
         "references": '["https://zh.wikipedia.org/wiki/%E8%B7%AF%E7%94%B1%E8%A1%A8"]'},
        
        # 数据链路层协议和设备
        {"name": "以太网", "category": "protocol", "layer": "数据链路层",
         "description": "以太网是一种局域网技术，采用CSMA/CD介质访问控制方法，是目前最流行的局域网标准。",
         "references": '["https://zh.wikipedia.org/wiki/%E4%BB%A5%E5%A4%AA%E7%BD%91"]'},
        {"name": "MAC地址", "category": "concept", "layer": "数据链路层",
         "description": "MAC地址是网络接口卡的物理地址，用于在局域网内唯一标识网络设备。",
         "references": '["https://zh.wikipedia.org/wiki/MAC%E5%9C%B0%E5%9D%80"]'},
        {"name": "交换机", "category": "device", "layer": "数据链路层",
         "description": "交换机是一种网络设备，工作在数据链路层，根据MAC地址进行数据包的转发。",
         "references": '["https://zh.wikipedia.org/wiki/%E4%BA%A4%E6%8D%A2%E6%9C%BA"]'},
        {"name": "VLAN", "category": "concept", "layer": "数据链路层",
         "description": "虚拟局域网(VLAN)将物理局域网划分为多个逻辑上独立的广播域，提高网络安全性和管理效率。",
         "references": '["https://zh.wikipedia.org/wiki/VLAN"]'},
        
        # 物理层设备和概念
        {"name": "网卡", "category": "device", "layer": "物理层",
         "description": "网络接口卡(NIC)是计算机连接网络的硬件设备，负责将数字信号转换为物理信号进行传输。",
         "references": '["https://zh.wikipedia.org/wiki/%E7%BD%91%E5%8D%A1"]'},
        {"name": "双绞线", "category": "concept", "layer": "物理层",
         "description": "双绞线是一种常用的网络传输介质，由两根绝缘导线相互缠绕而成，具有抗干扰能力。",
         "references": '["https://zh.wikipedia.org/wiki/%E5%8F%8C%E7%BA%A7%E7%BB%86"]'},
        {"name": "光纤", "category": "concept", "layer": "物理层",
         "description": "光纤是一种利用光信号传输数据的传输介质，具有传输速率高、抗干扰能力强等优点。",
         "references": '["https://zh.wikipedia.org/wiki/%E5%85%89%E7%BA%A4"]'},
        {"name": "集线器", "category": "device", "layer": "物理层",
         "description": "集线器是一种物理层设备，用于连接多个网络设备，将收到的信号广播到所有端口。",
         "references": '["https://zh.wikipedia.org/wiki/%E6%9E%A3%E6%9D%83%E5%99%A8"]'},
    ]
    
    for item in knowledge_data:
        db.add(KnowledgeItem(
            name=item["name"],
            category=item["category"],
            layer=item["layer"],
            description=item["description"],
            references=item["references"]
        ))
    
    db.commit()
    print("Knowledge data initialized successfully")


def create_database_if_not_exists():
    """创建数据库（如果不存在）"""
    try:
        import pymysql
        from pymysql.cursors import DictCursor
        
        conn = pymysql.connect(
            host=DB_HOST,
            port=int(DB_PORT),
            user=DB_USER,
            password=DB_PASSWORD,
            cursorclass=DictCursor
        )
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.commit()
        conn.close()
        print(f"Database {DB_NAME} created or already exists")
    except Exception as e:
        print(f"Error creating database: {e}")


def init_tables():
    """创建数据库表"""
    try:
        # 重新绑定到包含数据库的引擎
        engine_with_db = create_engine(DATABASE_URL, pool_pre_ping=True)
        Base.metadata.create_all(bind=engine_with_db)
        print("Database tables created successfully")
        return engine_with_db
    except Exception as e:
        print(f"Error creating tables: {e}")
        return engine


# 初始化数据库和表
create_database_if_not_exists()
engine = init_tables()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 初始化知识图谱数据
db = SessionLocal()
try:
    init_knowledge_data(db)
finally:
    db.close()


def get_db():
    """获取数据库会话"""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# FastAPI 应用
app = FastAPI(title="网络协议可视化系统 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务 - 图标
app.mount("/icons", StaticFiles(directory="static/icons"), name="icons")

# ── TCP 连接状态 ──────────────────────────────────────────────

TCP_INITIAL = {
    "clientState": "CLOSED",
    "serverState": "LISTEN",
    "connectionStatus": "idle",  # idle | established
}

tcp_connection: dict[str, str] = dict(TCP_INITIAL)


def _tcp_snapshot() -> dict[str, str]:
    return dict(tcp_connection)


def _make_tcp_step(
    step: int,
    packet: str,
    from_node: str,
    to_node: str,
    message: str,
    client_state: str,
    server_state: str,
    *,
    direction: str = "forward",
) -> dict[str, Any]:
    return {
        "step": step,
        "packet": packet,
        "from": from_node,
        "to": to_node,
        "message": message,
        "clientState": client_state,
        "serverState": server_state,
        "direction": direction,
    }


def _build_handshake() -> dict[str, Any]:
    steps = [
        _make_tcp_step(
            1, "SYN", "client", "server",
            "客户端发送 SYN（seq=x），请求建立连接",
            "SYN-SENT", "LISTEN", direction="forward",
        ),
        _make_tcp_step(
            2, "SYN+ACK", "server", "client",
            "服务器回复 SYN+ACK（seq=y, ack=x+1），确认并同步",
            "SYN-SENT", "SYN-RCVD", direction="backward",
        ),
        _make_tcp_step(
            3, "ACK", "client", "server",
            "客户端发送 ACK（ack=y+1），三次握手完成",
            "ESTABLISHED", "ESTABLISHED", direction="forward",
        ),
    ]
    return {
        "mode": "handshake",
        "steps": steps,
        "finalResult": "TCP 连接建立成功 — 双方进入 ESTABLISHED 状态",
        "clientState": "ESTABLISHED",
        "serverState": "ESTABLISHED",
        "connectionStatus": "established",
    }


def _build_teardown() -> dict[str, Any]:
    steps = [
        _make_tcp_step(
            1, "FIN", "client", "server",
            "客户端发送 FIN（seq=m），请求释放连接",
            "FIN-WAIT-1", "ESTABLISHED", direction="forward",
        ),
        _make_tcp_step(
            2, "ACK", "server", "client",
            "服务器回复 ACK（ack=m+1），确认收到 FIN",
            "FIN-WAIT-2", "CLOSE-WAIT", direction="backward",
        ),
        _make_tcp_step(
            3, "FIN", "server", "client",
            "服务器发送 FIN（seq=n），请求释放连接",
            "FIN-WAIT-2", "LAST-ACK", direction="backward",
        ),
        _make_tcp_step(
            4, "ACK", "client", "server",
            "客户端回复 ACK（ack=n+1），四次挥手完成",
            "TIME-WAIT", "CLOSED", direction="forward",
        ),
        _make_tcp_step(
            5, "—", "client", "client",
            "客户端等待 2MSL 超时后进入 CLOSED；服务器回到 LISTEN",
            "CLOSED", "LISTEN", direction="local",
        ),
    ]
    return {
        "mode": "teardown",
        "steps": steps,
        "finalResult": "TCP 连接释放成功 — 客户端 CLOSED，服务器 LISTEN",
        "clientState": "CLOSED",
        "serverState": "LISTEN",
        "connectionStatus": "idle",
    }


@app.get("/api/tcp/state")
def get_tcp_state() -> dict[str, Any]:
    return _tcp_snapshot()


@app.post("/api/tcp/handshake")
def tcp_handshake() -> dict[str, Any]:
    if tcp_connection["connectionStatus"] == "established":
        raise HTTPException(status_code=400, detail="连接已建立，请先释放连接或重置")
    result = _build_handshake()
    tcp_connection.update({
        "clientState": result["clientState"],
        "serverState": result["serverState"],
        "connectionStatus": result["connectionStatus"],
    })
    return result


@app.post("/api/tcp/teardown")
def tcp_teardown() -> dict[str, Any]:
    if tcp_connection["connectionStatus"] != "established":
        raise HTTPException(status_code=400, detail="连接未建立，无法释放")
    result = _build_teardown()
    tcp_connection.update({
        "clientState": result["clientState"],
        "serverState": result["serverState"],
        "connectionStatus": result["connectionStatus"],
    })
    return result


@app.post("/api/tcp/reset")
def tcp_reset() -> dict[str, Any]:
    global tcp_connection
    tcp_connection = dict(TCP_INITIAL)
    return {"message": "TCP 状态已重置", **_tcp_snapshot()}


# ── FTP 文件传输模拟 ──────────────────────────────────────────────

FTP_INITIAL = {
    "controlConnected": False,
    "authenticated": False,
    "username": "",
    "dataConnected": False,
    "transferMode": "",  # upload | download
    "transferComplete": False,
    "currentFile": "",
    "fileList": [],
}

ftp_session: dict[str, Any] = dict(FTP_INITIAL)


def _ftp_snapshot() -> dict[str, Any]:
    # 更新文件列表
    file_list = []
    if FTP_FILES_DIR.exists():
        for f in FTP_FILES_DIR.iterdir():
            if f.is_file() and not f.name.startswith('.'):
                file_list.append(f.name)
    file_list.sort()
    
    return {
        "controlConnected": ftp_session["controlConnected"],
        "authenticated": ftp_session["authenticated"],
        "username": ftp_session["username"],
        "dataConnected": ftp_session["dataConnected"],
        "transferMode": ftp_session["transferMode"],
        "transferComplete": ftp_session["transferComplete"],
        "currentFile": ftp_session["currentFile"],
        "fileList": file_list,
    }


def _make_ftp_step(
    step: int,
    action: str,
    from_node: str,
    to_node: str,
    message: str,
    *,
    packet_type: str | None = None,
    direction: str = "forward",
) -> dict[str, Any]:
    return {
        "step": step,
        "action": action,
        "from": from_node,
        "to": to_node,
        "message": message,
        "packetType": packet_type,
        "direction": direction,
    }


@app.get("/api/ftp/state")
def get_ftp_state() -> dict[str, Any]:
    return _ftp_snapshot()


@app.post("/api/ftp/connect")
def ftp_connect() -> dict[str, Any]:
    if ftp_session["controlConnected"]:
        raise HTTPException(status_code=400, detail="控制连接已建立")
    
    steps = [
        _make_ftp_step(1, "connect", "client", "server", "客户端向 FTP 服务器 21 端口发起 TCP 连接请求", packet_type="SYN", direction="forward"),
        _make_ftp_step(2, "connect", "server", "client", "服务器回复 SYN+ACK，确认建立连接", packet_type="SYN+ACK", direction="backward"),
        _make_ftp_step(3, "connect", "client", "server", "客户端发送 ACK，控制连接建立完成", packet_type="ACK", direction="forward"),
        _make_ftp_step(4, "connect", "server", "client", "服务器返回 220 欢迎消息：'Welcome to FTP server'", packet_type="220", direction="backward"),
    ]
    
    ftp_session["controlConnected"] = True
    
    return {
        "mode": "connect",
        "steps": steps,
        "finalResult": "FTP 控制连接建立成功",
        **_ftp_snapshot(),
    }


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, description="用户名")
    password: str = Field(..., min_length=1, description="密码")


@app.post("/api/ftp/login")
def ftp_login(body: LoginRequest) -> dict[str, Any]:
    if not ftp_session["controlConnected"]:
        raise HTTPException(status_code=400, detail="请先建立控制连接")
    if ftp_session["authenticated"]:
        raise HTTPException(status_code=400, detail="已登录")
    
    steps = [
        _make_ftp_step(1, "login", "client", "server", f"客户端发送 USER 命令：用户名 '{body.username}'", packet_type="USER", direction="forward"),
        _make_ftp_step(2, "login", "server", "client", "服务器返回 331：需要密码", packet_type="331", direction="backward"),
        _make_ftp_step(3, "login", "client", "server", "客户端发送 PASS 命令：密码 '******'", packet_type="PASS", direction="forward"),
    ]
    
    # 数据库验证
    db = next(get_db())
    user = db.query(FTPUser).filter(FTPUser.username == body.username).first()
    
    if user and bcrypt.checkpw(body.password.encode('utf-8'), user.password_hash.encode('utf-8')):
        steps.append(_make_ftp_step(4, "login", "server", "client", "服务器返回 230：登录成功", packet_type="230", direction="backward"))
        ftp_session["authenticated"] = True
        ftp_session["username"] = body.username
        
        return {
            "mode": "login",
            "steps": steps,
            "finalResult": f"用户 '{body.username}' 登录成功",
            **_ftp_snapshot(),
        }
    else:
        steps.append(_make_ftp_step(4, "login", "server", "client", "服务器返回 530：用户名或密码错误", packet_type="530", direction="backward"))
        raise HTTPException(status_code=401, detail="用户名或密码错误")


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, description="密码")
    email: str | None = Field(None, description="邮箱（可选）")


@app.post("/api/ftp/register")
def ftp_register(body: RegisterRequest) -> dict[str, Any]:
    db = next(get_db())
    
    # 检查用户名是否已存在
    existing_user = db.query(FTPUser).filter(FTPUser.username == body.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    # 加密密码
    hashed = bcrypt.hashpw(body.password.encode('utf-8'), bcrypt.gensalt())
    
    # 创建新用户
    new_user = FTPUser(
        username=body.username,
        password_hash=hashed.decode('utf-8'),
        email=body.email,
        created_at=datetime.now()
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return {
        "message": "注册成功",
        "username": new_user.username,
        "email": new_user.email,
        "created_at": new_user.created_at.isoformat()
    }


@app.get("/api/ftp/files")
def list_files() -> dict[str, Any]:
    db = next(get_db())
    files = db.query(FTPFile).order_by(FTPFile.upload_time.desc()).all()
    file_list = [
        {
            "id": f.id,
            "filename": f.filename,
            "upload_user": f.upload_user,
            "upload_time": f.upload_time.isoformat(),
            "file_size": f.file_size
        }
        for f in files
    ]
    return {
        "files": file_list,
        "ftp_files_dir": str(FTP_FILES_DIR),
        "local_files": _ftp_snapshot()["fileList"]
    }


class TransferRequest(BaseModel):
    filename: str = Field(..., min_length=1, description="文件名")
    mode: str = Field(..., pattern="^(upload|download)$", description="传输模式")


@app.post("/api/ftp/transfer")
def ftp_transfer(body: TransferRequest) -> dict[str, Any]:
    if not ftp_session["controlConnected"]:
        raise HTTPException(status_code=400, detail="请先建立控制连接")
    if not ftp_session["authenticated"]:
        raise HTTPException(status_code=400, detail="请先登录")
    if ftp_session["dataConnected"]:
        raise HTTPException(status_code=400, detail="数据传输中")
    
    ftp_session["transferMode"] = body.mode
    ftp_session["currentFile"] = body.filename
    
    if body.mode == "download":
        file_path = FTP_FILES_DIR / body.filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"文件 {body.filename} 不存在")
        
        steps = [
            _make_ftp_step(1, "transfer", "client", "server", f"客户端发送 PASV 命令，请求被动模式建立数据连接", packet_type="PASV", direction="forward"),
            _make_ftp_step(2, "transfer", "server", "client", "服务器返回 227：进入被动模式，开放数据端口", packet_type="227", direction="backward"),
            _make_ftp_step(3, "transfer", "client", "server", f"客户端发送 RETR 命令：请求下载文件 '{body.filename}'", packet_type="RETR", direction="forward"),
            _make_ftp_step(4, "transfer", "server", "client", "服务器返回 150：打开数据连接，准备传输", packet_type="150", direction="backward"),
            _make_ftp_step(5, "transfer", "server", "client", f"服务器通过数据连接发送文件数据：{body.filename} (size: {file_path.stat().st_size} bytes)", packet_type="DATA", direction="backward"),
            _make_ftp_step(6, "transfer", "server", "client", "服务器返回 226：传输完成，关闭数据连接", packet_type="226", direction="backward"),
        ]
        final_result = f"文件 '{body.filename}' 下载成功"
    else:
        steps = [
            _make_ftp_step(1, "transfer", "client", "server", f"客户端发送 PASV 命令，请求被动模式建立数据连接", packet_type="PASV", direction="forward"),
            _make_ftp_step(2, "transfer", "server", "client", "服务器返回 227：进入被动模式，开放数据端口", packet_type="227", direction="backward"),
            _make_ftp_step(3, "transfer", "client", "server", f"客户端发送 STOR 命令：请求上传文件 '{body.filename}'", packet_type="STOR", direction="forward"),
            _make_ftp_step(4, "transfer", "server", "client", "服务器返回 150：打开数据连接，准备接收", packet_type="150", direction="backward"),
            _make_ftp_step(5, "transfer", "client", "server", f"客户端通过数据连接发送文件数据：{body.filename}", packet_type="DATA", direction="forward"),
            _make_ftp_step(6, "transfer", "server", "client", "服务器返回 226：传输完成，关闭数据连接", packet_type="226", direction="backward"),
        ]
        final_result = f"文件 '{body.filename}' 上传成功"
    
    ftp_session["dataConnected"] = True
    ftp_session["transferComplete"] = True
    
    return {
        "mode": body.mode,
        "steps": steps,
        "finalResult": final_result,
        **_ftp_snapshot(),
    }


@app.post("/api/ftp/upload")
async def upload_file(file: UploadFile = File(...)):
    import traceback
    logger = logging.getLogger("ftp_upload")
    
    logger.info("=" * 60)
    logger.info("【文件上传】开始处理上传请求")
    logger.info(f"【文件上传】文件名: {file.filename}")
    logger.info(f"【文件上传】文件类型: {file.content_type}")
    logger.info(f"【文件上传】当前认证状态: {ftp_session['authenticated']}")
    logger.info(f"【文件上传】当前用户: {ftp_session['username']}")
    logger.info(f"【文件上传】存储目录: {FTP_FILES_DIR}")
    logger.info(f"【文件上传】存储目录存在: {FTP_FILES_DIR.exists()}")
    logger.info(f"【文件上传】存储目录可写: {os.access(FTP_FILES_DIR, os.W_OK)}")
    
    # 检查是否已登录
    if not ftp_session["authenticated"]:
        logger.error("【文件上传】失败：用户未登录")
        logger.info("=" * 60)
        raise HTTPException(status_code=401, detail="请先登录")
    
    try:
        # 检查文件名
        if not file.filename:
            logger.error("【文件上传】失败：文件名为空")
            raise HTTPException(status_code=400, detail="文件名不能为空")
        
        # 读取文件内容
        logger.info("【文件上传】正在读取文件内容...")
        content = await file.read()
        file_size = len(content)
        logger.info(f"【文件上传】文件大小: {file_size} bytes")
        
        if file_size == 0:
            logger.error("【文件上传】失败：上传的文件为空")
            raise HTTPException(status_code=400, detail="不能上传空文件")
        
        # 构建文件路径
        file_path = FTP_FILES_DIR / file.filename
        logger.info(f"【文件上传】目标文件路径: {file_path}")
        
        # 检查同名文件
        if file_path.exists():
            logger.warning(f"【文件上传】文件已存在，将覆盖: {file_path}")
        
        # 保存文件
        logger.info("【文件上传】正在写入文件到磁盘...")
        try:
            with open(file_path, "wb") as f:
                f.write(content)
            logger.info(f"【文件上传】文件写入成功: {file_path}")
        except PermissionError as e:
            logger.error(f"【文件上传】失败：没有写入权限: {e}")
            raise HTTPException(status_code=500, detail=f"没有文件写入权限: {str(e)}")
        except OSError as e:
            logger.error(f"【文件上传】失败：磁盘写入错误: {e}")
            raise HTTPException(status_code=500, detail=f"磁盘写入错误: {str(e)}")
        
        # 验证文件已保存
        if not file_path.exists():
            logger.error("【文件上传】失败：文件保存后未找到")
            raise HTTPException(status_code=500, detail="文件保存失败")
        
        actual_size = file_path.stat().st_size
        logger.info(f"【文件上传】磁盘上文件实际大小: {actual_size} bytes")
        
        # 保存到数据库
        logger.info("【文件上传】正在保存到数据库...")
        try:
            db = next(get_db())
            new_file = FTPFile(
                filename=file.filename,
                upload_user=ftp_session["username"],
                upload_time=datetime.now(),
                file_path=str(file_path),
                file_size=file_size
            )
            db.add(new_file)
            db.commit()
            db.refresh(new_file)
            logger.info(f"【文件上传】数据库记录成功，ID: {new_file.id}")
        except Exception as e:
            logger.error(f"【文件上传】失败：数据库错误: {e}")
            logger.error(f"【文件上传】错误堆栈: {traceback.format_exc()}")
            # 数据库失败不影响文件已保存，清理已保存的文件
            if file_path.exists():
                file_path.unlink()
                logger.info(f"【文件上传】已清理文件: {file_path}")
            raise HTTPException(status_code=500, detail=f"数据库错误: {str(e)}")
        
        logger.info(f"【文件上传】✓ 全部完成，文件 '{file.filename}' 上传成功")
        logger.info("=" * 60)
        
        return {
            "message": "文件上传成功",
            "filename": file.filename,
            "file_size": file_size,
            "upload_user": ftp_session["username"],
            "upload_time": new_file.upload_time.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"【文件上传】未预期错误: {e}")
        logger.error(f"【文件上传】错误堆栈: {traceback.format_exc()}")
        logger.info("=" * 60)
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@app.get("/api/ftp/download/{filename}")
def download_file(filename: str):
    import traceback
    logger = logging.getLogger("ftp_download")
    
    logger.info("=" * 60)
    logger.info("【文件下载】开始处理下载请求")
    logger.info(f"【文件下载】请求文件名: {filename}")
    logger.info(f"【文件下载】当前认证状态: {ftp_session['authenticated']}")
    logger.info(f"【文件下载】当前用户: {ftp_session['username']}")
    logger.info(f"【文件下载】存储目录: {FTP_FILES_DIR}")
    logger.info(f"【文件下载】存储目录存在: {FTP_FILES_DIR.exists()}")
    
    # 检查是否已登录
    if not ftp_session["authenticated"]:
        logger.error("【文件下载】失败：用户未登录")
        logger.info("=" * 60)
        raise HTTPException(status_code=401, detail="请先登录")
    
    try:
        # 构建文件路径
        file_path = FTP_FILES_DIR / filename
        logger.info(f"【文件下载】目标文件路径: {file_path}")
        
        # 检查文件是否存在
        if not file_path.exists():
            logger.error(f"【文件下载】失败：文件不存在: {file_path}")
            # 列出目录中的文件以辅助调试
            try:
                available_files = [f.name for f in FTP_FILES_DIR.iterdir() if f.is_file()]
                logger.info(f"【文件下载】目录中可用的文件: {available_files}")
            except Exception as e:
                logger.error(f"【文件下载】无法列出目录文件: {e}")
            raise HTTPException(status_code=404, detail=f"文件 '{filename}' 不存在")
        
        # 检查文件是否可读
        if not os.access(file_path, os.R_OK):
            logger.error(f"【文件下载】失败：文件没有读取权限: {file_path}")
            raise HTTPException(status_code=500, detail="文件没有读取权限")
        
        # 获取文件信息
        file_size = file_path.stat().st_size
        file_stat = file_path.stat()
        logger.info(f"【文件下载】文件大小: {file_size} bytes")
        logger.info(f"【文件下载】文件最后修改时间: {datetime.fromtimestamp(file_stat.st_mtime)}")
        logger.info(f"【文件下载】正在读取并返回文件流...")
        
        logger.info(f"【文件下载】✓ 准备返回文件: {filename}")
        logger.info("=" * 60)
        
        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type="application/octet-stream"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"【文件下载】未预期错误: {e}")
        logger.error(f"【文件下载】错误堆栈: {traceback.format_exc()}")
        logger.info("=" * 60)
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


@app.post("/api/ftp/reset")
def ftp_reset() -> dict[str, Any]:
    global ftp_session
    ftp_session = dict(FTP_INITIAL)
    return {"message": "FTP 会话已重置", **_ftp_snapshot()}


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "网络协议可视化系统 API 运行中"}


# ── 知识图谱 API ──────────────────────────────────────────────

@app.get("/api/knowledge/graph")
def get_knowledge_graph(db: Session = Depends(get_db)) -> dict[str, Any]:
    """获取知识图谱数据 - 三层辐射式结构"""
    # 查询所有知识节点
    items = db.query(KnowledgeItem).all()
    
    # 构建节点列表
    nodes = []
    
    # 添加中心节点（硬编码，ID为0）
    nodes.append({
        "id": 0,
        "name": "计算机网络",
        "category": "root",
        "layer": None,
        "desc": "计算机网络是指将地理位置不同的具有独立功能的多台计算机及其外部设备，通过通信线路连接起来，在网络操作系统、网络管理软件及网络通信协议的管理和协调下，实现资源共享和信息传递的计算机系统。它是现代信息社会的基础设施，支撑着互联网、云计算、物联网等众多应用。",
        "url": "https://zh.wikipedia.org/wiki/%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C"
    })
    
    # 添加层节点和知识点节点
    for item in items:
        node_id = len(nodes)  # 使用列表索引作为ID
        node = {
            "id": node_id,
            "name": item.name,
            "category": item.category,
            "layer": item.layer,
            "desc": item.description or "暂无信息",
            "url": None
        }
        # 尝试解析references获取第一个链接
        if item.references:
            try:
                refs = json.loads(item.references)
                if refs and len(refs) > 0:
                    node["url"] = refs[0]
            except:
                pass
        nodes.append(node)
    
    # 构建边列表（动态生成关系）
    links = []
    
    # 获取层节点和知识点节点（排除根节点）
    layer_nodes = [n for n in nodes if n["category"] == "layer"]
    child_nodes = [n for n in nodes if n["category"] != "root" and n["category"] != "layer"]
    
    # 中心节点(0)连接到所有层节点
    for layer in layer_nodes:
        links.append({
            "source": 0,
            "target": layer["id"]
        })
    
    # 每个知识点节点连接到其所属的层节点
    for child in child_nodes:
        layer_name = child["layer"]
        if layer_name:
            # 找到对应的层节点
            target_layer = next((l for l in layer_nodes if l["layer"] == layer_name), None)
            if target_layer:
                links.append({
                    "source": child["id"],
                    "target": target_layer["id"]
                })
    
    return {
        "nodes": nodes,
        "links": links
    }


@app.get("/api/knowledge/item/{item_id}")
def get_knowledge_item(item_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """获取单个知识点详情"""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识点不存在")
    
    return {
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "layer": item.layer,
        "description": item.description or "",
        "references": item.references or "[]"
    }


@app.post("/api/knowledge/item")
def create_knowledge_item(
    name: str,
    category: str,
    layer: str | None = None,
    description: str | None = None,
    references: str | None = None,
    db: Session = Depends(get_db)
) -> dict[str, Any]:
    """创建知识点"""
    if db.query(KnowledgeItem).filter(KnowledgeItem.name == name).first():
        raise HTTPException(status_code=400, detail="知识点已存在")
    
    item = KnowledgeItem(
        name=name,
        category=category,
        layer=layer,
        description=description,
        references=references or "[]"
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    
    return {"message": "知识点创建成功", "item": {
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "layer": item.layer,
        "description": item.description,
        "references": item.references
    }}


@app.put("/api/knowledge/item/{item_id}")
def update_knowledge_item(
    item_id: int,
    name: str | None = None,
    category: str | None = None,
    layer: str | None = None,
    description: str | None = None,
    references: str | None = None,
    db: Session = Depends(get_db)
) -> dict[str, Any]:
    """更新知识点"""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识点不存在")
    
    if name:
        item.name = name
    if category:
        item.category = category
    if layer is not None:
        item.layer = layer
    if description is not None:
        item.description = description
    if references is not None:
        item.references = references
    
    db.commit()
    db.refresh(item)
    
    return {"message": "知识点更新成功", "item": {
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "layer": item.layer,
        "description": item.description,
        "references": item.references
    }}


@app.delete("/api/knowledge/item/{item_id}")
def delete_knowledge_item(item_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    """删除知识点"""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识点不存在")
    
    db.delete(item)
    db.commit()
    
    return {"message": "知识点删除成功"}


@app.get("/api/knowledge/layer/{layer_name}")
def get_layer_items(layer_name: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """获取某层的所有知识点"""
    items = db.query(KnowledgeItem).filter(KnowledgeItem.layer == layer_name).all()
    
    layer_info = {
        "应用层": {
            "function": "为应用程序提供网络服务，处理应用层协议和用户交互",
            "protocols": ["HTTP", "HTTPS", "FTP", "SMTP", "DNS"],
            "devices": ["服务器", "客户端"],
            "data_unit": "报文(message)"
        },
        "传输层": {
            "function": "提供端到端的通信服务，确保数据可靠传输",
            "protocols": ["TCP", "UDP"],
            "devices": ["主机"],
            "data_unit": "段(segment)"
        },
        "网络层": {
            "function": "负责分组路由和转发，实现跨网络通信",
            "protocols": ["IP", "ICMP", "ARP"],
            "devices": ["路由器"],
            "data_unit": "分组(packet)"
        },
        "数据链路层": {
            "function": "处理相邻节点间的帧传输，进行差错检测",
            "protocols": ["以太网", "PPP"],
            "devices": ["交换机", "网桥"],
            "data_unit": "帧(frame)"
        },
        "物理层": {
            "function": "处理物理介质上的比特传输",
            "protocols": ["RS-232", "USB", "光纤传输"],
            "devices": ["网卡", "集线器", "中继器"],
            "data_unit": "比特(bit)"
        }
    }
    
    result = {
        "layer_name": layer_name,
        "info": layer_info.get(layer_name, {}),
        "items": [{
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "description": item.description,
            "references": item.references
        } for item in items]
    }
    
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
