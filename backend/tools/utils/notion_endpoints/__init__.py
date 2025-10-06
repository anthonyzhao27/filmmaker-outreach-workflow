"""
Notion API endpoints for filmmaker outreach workflow.

This module provides clean interfaces for interacting with Notion databases,
including retrieving and creating filmmaker records.
"""

from .get_from_notion import get_from_notion
from .post_to_notion import post_to_notion

__all__ = [
    "get_from_notion",
    "post_to_notion",
]
