import json
import os
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

import faiss
import numpy as np
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env")

if os.getenv("HF_ENDPOINT"):
    os.environ["HF_ENDPOINT"] = os.getenv("HF_ENDPOINT", "")

MODEL_NAME = os.getenv("MODEL_NAME", "openai/deepseek-chat")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)


def _resolve_cached_model_path(model_name: str) -> str:
    model_path = Path(model_name)
    if model_path.exists():
        return str(model_path)

    cache_root = (
        Path(os.getenv("HF_HOME", Path.home() / ".cache" / "huggingface"))
        / "hub"
    )
    repo_cache = cache_root / f"models--{model_name.replace('/', '--')}"
    refs_main = repo_cache / "refs" / "main"

    if refs_main.exists():
        snapshot_id = refs_main.read_text(encoding="utf-8").strip()
        snapshot_path = repo_cache / "snapshots" / snapshot_id
        has_model_file = (snapshot_path / "model.safetensors").exists() or (
            snapshot_path / "pytorch_model.bin"
        ).exists()
        if (snapshot_path / "config.json").exists() and has_model_file:
            return str(snapshot_path)

    return model_name


def _load_markdown_sections() -> list[dict]:
    sections = []

    for path in sorted(DATA_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        current_title = path.stem
        current_lines = []

        for line in content.splitlines():
            if line.startswith("## "):
                if current_lines:
                    sections.append(
                        {
                            "source": path.name,
                            "title": current_title,
                            "content": "\n".join(current_lines).strip(),
                        }
                    )
                current_title = line.removeprefix("## ").strip()
                current_lines = [line]
            else:
                current_lines.append(line)

        if current_lines:
            sections.append(
                {
                    "source": path.name,
                    "title": current_title,
                    "content": "\n".join(current_lines).strip(),
                }
            )

    return [section for section in sections if section["content"]]


@lru_cache(maxsize=1)
def _get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(_resolve_cached_model_path(EMBEDDING_MODEL))


def _embed_texts(texts: tuple[str, ...]) -> np.ndarray:
    model = _get_embedding_model()
    embeddings = model.encode(
        list(texts),
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    return embeddings.astype("float32")


@lru_cache(maxsize=1)
def _build_faiss_index() -> tuple[faiss.IndexFlatIP, tuple[dict, ...]]:
    sections = tuple(_load_markdown_sections())
    if not sections:
        raise ValueError(f"No markdown knowledge files found in {DATA_DIR}")

    texts = tuple(
        f"标题：{section['title']}\n来源：{section['source']}\n内容：{section['content']}"
        for section in sections
    )
    embeddings = _embed_texts(texts)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    return index, sections


def search_knowledge_base(query: str, top_k: int = 3) -> dict:
    """Search the smart hardware after-sales knowledge base with FAISS RAG.

    Use this tool when the user asks about device faults, error codes,
    network issues, pairing failures, firmware upgrade failures, low battery,
    signal strength, offline status, or troubleshooting steps.

    Args:
        query: The user's hardware support question.
        top_k: Number of relevant knowledge sections to return.

    Returns:
        A dictionary containing matched knowledge sections and source names.
    """
    query = query.strip()
    if not query:
        return {
            "status": "error",
            "error_message": "Query cannot be empty.",
        }

    try:
        index, sections = _build_faiss_index()
        query_embedding = _embed_texts((query,))
        safe_top_k = max(1, min(top_k, len(sections), 5))
        scores, indices = index.search(query_embedding, safe_top_k)
    except Exception as exc:
        return {
            "status": "error",
            "query": query,
            "error_message": f"Knowledge base retrieval failed: {exc}",
        }

    matches = []
    for score, index_id in zip(scores[0], indices[0]):
        if index_id < 0:
            continue

        section = sections[int(index_id)]
        matches.append(
            {
                "source": section["source"],
                "title": section["title"],
                "content": section["content"],
                "score": round(float(score), 4),
            }
        )

    if not matches:
        return {
            "status": "not_found",
            "query": query,
            "error_message": "No relevant knowledge section found.",
        }

    return {
        "status": "success",
        "query": query,
        "retrieval_method": "faiss_vector_search",
        "embedding_model": EMBEDDING_MODEL,
        "matches": matches,
    }


def query_device_status(device_id: str) -> dict:
    """Query mocked smart hardware device status by device ID.

    Use this tool when the user provides a device serial number, such as
    SN1001, and asks about online status, signal strength, firmware version,
    battery level, or recent device events.

    Args:
        device_id: Device serial number, for example SN1001.

    Returns:
        A dictionary containing the query status and matched device data.
    """
    normalized_device_id = device_id.strip().upper()
    if normalized_device_id.isdigit():
        normalized_device_id = f"SN{normalized_device_id}"

    devices_path = DATA_DIR / "mock_devices.json"

    try:
        with devices_path.open("r", encoding="utf-8") as file:
            devices = json.load(file)
    except FileNotFoundError:
        return {
            "status": "error",
            "error_message": f"Device data file not found: {devices_path}",
        }
    except json.JSONDecodeError as exc:
        return {
            "status": "error",
            "error_message": f"Device data file is invalid JSON: {exc}",
        }

    device = devices.get(normalized_device_id)
    if device is None:
        return {
            "status": "not_found",
            "device_id": normalized_device_id,
            "error_message": (
                "No mocked device status found for this device ID. "
                "Available demo IDs are SN1001, SN1002, and SN1003."
            ),
        }

    return {
        "status": "success",
        "device": device,
    }


root_agent = LlmAgent(
    model=LiteLlm(model=MODEL_NAME),
    name="smart_device_rag_agent",
    description="A RAG assistant for smart hardware after-sales support.",
    instruction=(
        "你是一个智能硬件售后助手。回答要清晰、准确、可执行。"
        "当用户提供设备 SN 或询问设备在线状态、信号、电量、固件版本、最近事件时，"
        "优先调用 query_device_status 工具查询模拟设备状态。"
        "当用户询问故障原因、排查步骤、配网、固件升级、红灯闪烁、离线、信号弱、电量低等问题时，"
        "优先调用 search_knowledge_base 工具检索售后知识库。"
        "回答售后问题时，应基于工具返回的知识库片段，并说明参考来源。"
        "回答时要区分工具返回的设备状态、知识库依据和你的排障建议。"
        "如果缺少信息，需要主动说明不确定之处，并向用户追问必要信息。"
        "不要编造不存在的设备状态、文档内容或故障原因。"
    ),
    tools=[query_device_status, search_knowledge_base],
)
