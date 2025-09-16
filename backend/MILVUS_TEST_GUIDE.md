# Milvus连接测试指南

本指南帮助您测试服务器是否能够正确连接到在线Milvus服务。

## 🚀 快速测试

### 1. 准备工作

确保您已经：
- 配置了 `.env` 文件中的Milvus相关参数
- 安装了项目依赖：`pip install -r requirements.txt`

### 2. 运行快速测试

```bash
cd backend
python quick_test.py
```

**预期输出（成功）：**
```
🔍 快速测试Milvus连接...
连接到: your-milvus-host.com:19530
✅ 连接成功！
服务器上有 0 个集合
```

**预期输出（失败）：**
```
❌ 连接失败: <error message>

请检查:
1. .env 文件是否配置正确
2. Milvus服务是否运行
3. 网络连接是否正常
```

## 🔧 详细测试

如果快速测试失败，可以运行详细测试获取更多信息：

```bash
python test_milvus_connection.py
```

这个脚本会进行以下测试：
1. **配置检查** - 显示当前配置信息
2. **网络连通性** - 测试能否连接到指定的主机和端口
3. **Milvus连接** - 测试Milvus服务连接
4. **权限测试** - 测试创建/删除集合的权限
5. **目标集合检查** - 检查项目使用的集合状态

## 📋 常见问题排查

### 问题1: 连接超时
```
❌ 连接失败: timeout
```

**可能原因和解决方案：**
- 检查Milvus服务器地址是否正确
- 确认Milvus服务是否正在运行
- 检查防火墙设置，确保端口19530开放
- 测试网络连通性：`telnet your-host 19530`

### 问题2: 认证失败
```
❌ 连接失败: authentication failed
```

**解决方案：**
- 检查用户名和密码是否正确
- 确认Milvus服务器是否启用了认证
- 验证用户是否有足够的权限

### 问题3: 权限不足
```
❌ 集合操作失败: permission denied
```

**解决方案：**
- 检查用户是否有创建/删除集合的权限
- 联系Milvus管理员分配相应权限

### 问题4: 配置文件问题
```
❌ 导入错误: No module named 'src'
```

**解决方案：**
- 确保在 `backend` 目录下运行测试
- 检查 `.env` 文件是否存在并配置正确
- 确保已安装所有依赖

## ⚙️ 配置检查清单

在测试前，请确保 `.env` 文件包含以下配置：

```bash
# 必需配置
MILVUS_HOST=your-milvus-host.com
MILVUS_PORT=19530
MILVUS_COLLECTION_NAME=video_subtitles
MILVUS_DIMENSION=768

# 可选配置（如果Milvus启用了认证）
MILVUS_USER=your-username
MILVUS_PASSWORD=your-password
```

## 🔍 手动验证步骤

如果自动测试仍有问题，可以手动验证：

### 1. 网络连通性测试
```bash
# Linux/Mac
telnet your-milvus-host.com 19530

# Windows
Test-NetConnection -ComputerName your-milvus-host.com -Port 19530
```

### 2. 使用Milvus CLI测试
```bash
# 安装Milvus CLI
pip install pymilvus[client]

# 连接测试
python -c "
from pymilvus import connections
connections.connect(host='your-host', port=19530)
print('连接成功!')
"
```

### 3. 浏览器访问（如果有Web界面）
某些Milvus部署可能提供Web管理界面，通常在：
- `http://your-host:9091` (Attu管理界面)
- 或其他管理端口

## 📞 获取帮助

如果测试仍然失败，请收集以下信息：
1. 完整的错误信息
2. `.env` 配置（隐藏敏感信息）
3. 网络环境信息
4. Milvus服务器版本和配置

然后可以：
- 查看Milvus官方文档
- 联系Milvus服务提供商
- 检查服务器防火墙和网络配置
