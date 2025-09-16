# 配置管理说明

本项目使用统一的配置管理系统，通过环境变量进行配置。

## 配置方式

1. 复制 `env.example` 文件并重命名为 `.env`
   ```bash
   cp env.example .env
   ```

2. 根据实际情况修改 `.env` 文件中的配置值

3. 在运行应用前加载环境变量：
   ```bash
   # 方式1：使用 export 命令
   export $(cat .env | xargs)
   
   # 方式2：使用 source 命令
   source .env
   
   # 方式3：在应用启动脚本中自动加载
   python -m dotenv run python main.py
   ```

## 配置项说明

### 应用配置 (APP_*)
- `APP_DEBUG`: 是否开启调试模式
- `APP_LOG_LEVEL`: 日志级别 (DEBUG, INFO, WARNING, ERROR)
- `APP_HOST`: 服务监听地址
- `APP_PORT`: 服务端口
- `APP_DEFAULT_TOP_K`: 默认检索结果数量
- `APP_CHUNK_INTERVAL_SECONDS`: 字幕分块时间间隔（秒）

### Milvus配置 (MILVUS_*)
- `MILVUS_HOST`: Milvus服务器地址
- `MILVUS_PORT`: Milvus服务器端口
- `MILVUS_USER`: Milvus用户名（可选）
- `MILVUS_PASSWORD`: Milvus密码（可选）
- `MILVUS_COLLECTION_NAME`: 集合名称
- `MILVUS_DIMENSION`: 向量维度

### Embedding服务配置 (EMBEDDING_*)
- `EMBEDDING_BAILIAN_API_KEY`: 阿里云百炼API密钥
- `EMBEDDING_BAILIAN_MODEL`: 百炼Embedding模型名称 (如: text-embedding-v4)
- `EMBEDDING_OPENAI_API_KEY`: OpenAI API密钥（可选）
- `EMBEDDING_OPENAI_MODEL`: OpenAI Embedding模型名称（可选）
- `EMBEDDING_DEFAULT_SERVICE`: 默认embedding服务 (bailian/openai)

**注意**: 项目使用 LangChain 统一管理embedding服务，支持批量向量化以提高性能。

### LLM服务配置 (LLM_*)
- `LLM_BAILIAN_LLM_API_KEY`: 阿里云百炼LLM API密钥
- `LLM_BAILIAN_LLM_ENDPOINT`: 百炼LLM服务端点
- `LLM_BAILIAN_LLM_MODEL`: 百炼LLM模型名称
- `LLM_DEFAULT_LLM_SERVICE`: 默认LLM服务 (bailian/openai)
- `LLM_MAX_TOKENS`: 最大生成token数
- `LLM_TEMPERATURE`: 生成温度
- `LLM_TOP_P`: Top-p采样参数

### B站配置 (BILIBILI_*)
- `BILIBILI_SESSION_TOKEN`: B站SESSDATA cookie（可选）

## 使用示例

### 在代码中使用配置

```python
from backend.src.core.config import get_settings

# 获取配置（自动从环境变量加载）
settings = get_settings()

# 使用Milvus配置
milvus_params = settings.get_milvus_connection_params()

# 使用embedding配置
embedding_config = settings.get_embedding_config()

# 使用LLM配置
llm_config = settings.get_llm_config()

# 验证配置完整性
validation_result = settings.validate_config()
print(f"配置验证结果: {validation_result}")
```

### 配置验证

系统提供配置验证功能，可以检查必要的配置项是否已正确设置：

```python
from backend.src.core.config import get_settings

settings = get_settings()
validation_result = settings.validate_config()

# validation_result 示例:
# {
#     "milvus_basic": True,
#     "embedding": True,
#     "llm": False  # 表示LLM配置不完整
# }
```

## 配置优先级

1. 环境变量（直接设置的环境变量）
2. .env 文件中的变量
3. 默认值（最低优先级）

## 安全注意事项

1. **不要将 `.env` 文件提交到版本控制系统**
   - 确保 `.env` 已添加到 `.gitignore` 文件中
2. 在生产环境中，推荐直接设置环境变量而不是使用 `.env` 文件
3. 定期轮换API密钥和访问凭证
4. 确保 `.env` 文件的文件权限设置正确（如 600）
   ```bash
   chmod 600 .env
   ```

## 故障排除

### 常见问题

1. **配置加载失败**
   - 检查 `.env` 文件格式是否正确
   - 确认环境变量名称是否正确
   - 确保 `.env` 文件已正确加载

2. **Milvus连接失败**
   - 确认Milvus服务是否正常运行
   - 检查网络连接和防火墙设置
   - 验证用户名和密码是否正确

3. **API调用失败**
   - 检查API密钥是否有效
   - 确认网络连接是否正常
   - 验证服务端点URL是否正确

### 调试技巧

开启调试模式以获取更详细的日志信息：

```bash
export APP_DEBUG=true
export APP_LOG_LEVEL=DEBUG
```

或在 `.env` 文件中设置：

```bash
APP_DEBUG=true
APP_LOG_LEVEL=DEBUG
```
