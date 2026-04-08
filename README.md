# PydanticAI Commerce World

基于 [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) 能力搭建的多角色电商仿真世界。

角色范围：

- 消费者 `Customer`
- 商家 `Merchant`
- 支付商 `Payment Provider`
- 平台 `Platform`
- 供应方 `Supplier`
- 线下门店 `Store`
- 物流接单方 `Logistics`

协议设计：

- `MCP`：给 agent 提供世界快照、低库存、物流队列等工具
- `A2A`：给消费者、商家、支付 agent 暴露独立服务入口
- `AG-UI`：为前端对话流提供协议化 UI 入口

LLM 接入：

- 使用 OpenAI 兼容接口模式
- 默认基地址为 `https://api.zhizengzeng.com/v1`
- 默认模型为 `gpt-5.4-nano`
- 配置文件通过 `.env` 读取
- 价格参考地址：`https://openai.com/api/pricing/`
- 模型列表参考地址：`https://platform.openai.com/docs/models`

## 启动

```bash
cd D:\pydantic-ai-commerce-world
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
python -m uvicorn app.main:app --reload
```

访问：

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/merchant`
- `http://127.0.0.1:8000/docs`

协议入口：

- `/protocols/a2a/customer`
- `/protocols/a2a/merchant`
- `/protocols/a2a/payment`
- `/protocols/ag-ui/customer`

环境变量：

```env
COMMERCE_WORLD_OPENAI_BASE_URL=https://api.zhizengzeng.com/v1
COMMERCE_WORLD_OPENAI_API_KEY=your-key
COMMERCE_WORLD_LLM_MODEL=gpt-5.4-nano
COMMERCE_WORLD_DEFAULT_USE_TEST_MODEL=false
```
