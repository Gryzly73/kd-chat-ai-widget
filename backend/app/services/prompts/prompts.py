import asyncio
from pathlib import Path
from typing import Dict, Tuple

from app.core.config import settings
from app.schemas.prompt import PromptFile
from app.services.utils.yaml_files import read_yaml_file

_prompts_cache: Dict[Path, Tuple[float, PromptFile]] = {}
_cache_lock = asyncio.Lock()


async def get_prompts(path: Path = settings.ai.prompts_path) -> PromptFile:
    """Get prompts from YAML file with simple in-memory caching."""
    resolved_path = Path(path).resolve()

    async with _cache_lock:
        cached = _prompts_cache.get(resolved_path)
        if cached:
            try:
                current_mtime = resolved_path.stat().st_mtime
            except FileNotFoundError:
                current_mtime = None

            if cached[0] == current_mtime:
                return cached[1]

    yaml_dict = await read_yaml_file(resolved_path)
    prompt_file = PromptFile(**yaml_dict)

    try:
        fresh_mtime = resolved_path.stat().st_mtime
    except FileNotFoundError:
        fresh_mtime = None

    async with _cache_lock:
        cache_key_mtime = fresh_mtime if fresh_mtime is not None else -1.0
        _prompts_cache[resolved_path] = (cache_key_mtime, prompt_file)

    return prompt_file


async def clear_prompts_cache() -> None:
    """Clear cached prompts (useful for tests or hot reload)."""
    async with _cache_lock:
        _prompts_cache.clear()
