"""Tool that lets an agent fetch a blueprint image from Blob storage by name."""

from typing import Annotated

from agent_framework import Content
from pydantic import Field

from worker.tools.azurite_blob import get_blob


def get_blueprint_image(
    blob_name: Annotated[str, Field(description="Exact name of the blueprint PNG in the blueprints container.")],
) -> Content:
    """Download a blueprint page image so it can be inspected visually."""
    # Return Content, not raw bytes, so the model receives an image instead of JSON-serialized bytes.
    return Content.from_data(data=get_blob("blueprints", blob_name), media_type="image/png")
