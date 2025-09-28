from pathlib import Path

from app.core.config import settings
from app.schemas.prompt import PromptFile
from app.services.utils.yaml_files import read_yaml_file


async def get_prompts(path: Path = settings.ai.prompts_path) -> PromptFile:
    """Get prompts from YAML file"""
    yaml_dict = await read_yaml_file(path)
    return PromptFile(**yaml_dict)
