import httpx

from quantkld.errors import UsageError
from quantkld.servers.base import ServerAdapter, ServerConnection
from quantkld.servers.llamacpp import LlamacppAdapter
from quantkld.servers.sglang import SglangAdapter
from quantkld.servers.trtllm import TrtllmAdapter
from quantkld.servers.vllm import VllmAdapter

ADAPTERS: dict[str, type[ServerAdapter]] = {
    "vllm": VllmAdapter,
    "sglang": SglangAdapter,
    "trtllm": TrtllmAdapter,
    "llamacpp": LlamacppAdapter,
}
SERVER_NAMES = tuple(ADAPTERS)


def create_adapter(
    name: str,
    base_url: str,
    model: str,
    api_key: str | None = None,
    timeout: float = 120.0,
    transport: httpx.BaseTransport | None = None,
) -> ServerAdapter:
    adapter_class = ADAPTERS.get(name)
    if adapter_class is None:
        raise UsageError(f"unknown server '{name}'; choose one of {', '.join(SERVER_NAMES)}")
    connection = ServerConnection(base_url, api_key=api_key, timeout=timeout, transport=transport)
    return adapter_class(connection, model)
