"""Extract project team details from a blueprint blob using Labrador."""

import asyncio

from agent_framework import Message
from azure.identity.aio import DefaultAzureCredential
from durabletask import task

from worker.agents.labrador import get_labrador_agent

def labrador_extract_team_activity(_context: task.ActivityContext, blob_name: str) -> str:
    async def invoke_labrador() -> str:
        # Only the blob name is sent; Labrador fetches the image with its get_blueprint_image tool.
        message = Message(
            "user",
            [f"Extract the project team and contact information from the blueprint page in blob {blob_name!r}."],
        )

        async with DefaultAzureCredential() as credential:
            agent = get_labrador_agent(credential)
            async with agent.client:
                response = await agent.run(message)
            return response.text

    return asyncio.run(invoke_labrador())