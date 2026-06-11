# Smart Device RAG Agent

基于 Google ADK 的智能硬件售后 RAG 对话 Agent。项目使用 FAISS 做本地向量检索，将 FAQ、故障排查文档和设备状态说明作为知识库，并通过 ADK 工具调用完成知识库检索和模拟设备状态查询。

## Features

- Google ADK Agent 框架
- LiteLLM 接入 OpenAI-compatible 模型服务
- SentenceTransformer 文本向量化
- FAISS 本地向量检索
- Markdown 知识库按二级标题切分
- 模拟设备状态查询工具
- 基于工具结果生成排障建议

## Project Structure

```text
smart_device_rag_agent/
├─ agent.py
├─ .env.example
└─ data/
   ├─ faq.md
   ├─ troubleshooting.md
   ├─ device_status_guide.md
   └─ mock_devices.json
```

## Setup

```powershell
conda activate py311
pip install -r requirements.txt
```

Copy `.env.example` to `smart_device_rag_agent/.env`, then fill in your own API configuration:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_API_BASE=https://your-openai-compatible-endpoint/v1
MODEL_NAME=openai/deepseek-chat
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
HF_ENDPOINT=https://hf-mirror.com
```

## Run

```powershell
conda activate py311
$env:PYTHONUTF8 = "1"
adk run smart_device_rag_agent
```

Example questions:

```text
网关红灯一直闪怎么办？
SN1001 固件升级后离线了，帮我排查。
```

## Implementation Notes

- `search_knowledge_base` loads Markdown files, splits them by `##` headings, embeds sections with SentenceTransformer, and retrieves related sections with FAISS.
- `query_device_status` reads mocked device status from `mock_devices.json`.
- FAISS index is built in memory and cached during process runtime with `lru_cache`; it is not persisted to disk in the current MVP.
- The dataset is simulated for an intelligent hardware after-sales support scenario.
