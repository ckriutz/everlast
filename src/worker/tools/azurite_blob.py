"""Simple helpers for storing blobs in Azurite."""

import os
from typing import BinaryIO

from azure.core.exceptions import ResourceExistsError
from azure.storage.blob import ContainerClient

DEFAULT_CONNECTION_STRING = "UseDevelopmentStorage=true"
DEFAULT_API_VERSION = "2023-11-03"


def _get_container_client(
    container_name: str, connection_string: str | None = None
) -> ContainerClient:
    connection_string = (
        connection_string
        or os.getenv("AZURITE_CONNECTION_STRING")
        or os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        or DEFAULT_CONNECTION_STRING
    )
    return ContainerClient.from_connection_string(
        connection_string,
        container_name,
        api_version=os.getenv("AZURITE_API_VERSION") or DEFAULT_API_VERSION,
    )


def add_blob(
    container_name: str,
    blob_name: str,
    data: bytes | str | BinaryIO,
    *,
    connection_string: str | None = None,
    overwrite: bool = True,
) -> None:
    """Add bytes, text, or a file-like object to a container."""
    with _get_container_client(container_name, connection_string) as container:
        try:
            container.create_container()
        except ResourceExistsError:
            pass
        container.upload_blob(blob_name, data, overwrite=overwrite)


def get_blob(
    container_name: str,
    blob_name: str,
    *,
    connection_string: str | None = None,
) -> bytes:
    """Download a blob and return its contents as bytes."""
    with _get_container_client(container_name, connection_string) as container:
        return container.download_blob(blob_name).readall()


def delete_blob(
    container_name: str,
    blob_name: str,
    *,
    connection_string: str | None = None,
) -> None:
    """Delete a blob from a container."""
    with _get_container_client(container_name, connection_string) as container:
        container.delete_blob(blob_name)
