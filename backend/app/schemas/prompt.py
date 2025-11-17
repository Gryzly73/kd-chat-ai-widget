"""Pydantic schemas for base prompt structure used by AI responses."""

from typing import Dict, Optional

from pydantic import BaseModel, Field


class Prompt(BaseModel):
    """Schema for prompt."""

    name: str = Field(..., description="Prompt name")
    description: str = Field(..., description="Prompt description")
    content: str = Field(..., description="Prompt content")


class PromptFile(BaseModel):
    """Schema for prompts."""

    example_prompt: Prompt = Field(
        ..., description="Example prompt definition"
    )
    base_prompt: Prompt = Field(..., description="Base prompt definition")
    class_prompt: Prompt = Field(
        ..., description="Classification prompt definition"
    )
    nav_prompt: Prompt = Field(..., description="Navigation prompt definition")
    site_map_prompt: Prompt = Field(
        ..., description="Site map polishing prompt"
    )
    clarify_prompt: Prompt = Field(
        ...,
        description="Clarification prompt for generating short user questions",
    )
    image_product_prompt: Prompt = Field(
        ...,
        description="Prompt for extracting product information from images",
    )
    image_product_candidates_prompt: Prompt = Field(
        ...,
        description="Prompt for generating ranked product candidates from images",
    )
