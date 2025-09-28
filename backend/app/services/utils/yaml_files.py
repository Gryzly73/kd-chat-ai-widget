import json
from pathlib import Path

import aiofiles
import yaml


async def read_yaml_file(path: Path, as_json: bool = False) -> dict | str:
    """Read YAML file asynchronously and return dict or JSON string"""

    async with aiofiles.open(path, "r", encoding="utf-8") as f:
        content = await f.read()
    data = yaml.safe_load(content)
    return json.dumps(data, ensure_ascii=False, indent=2) if as_json else data
