import asyncio
from collections.abc import Generator

from agent_framework import Content, Message
from azure.identity.aio import DefaultAzureCredential
from durabletask import task

from worker.agents.surveyor import get_surveyor_agent
from worker.tools.azurite_blob import get_blob

def surveyor_extract_title_activity(_context: task.ActivityContext, blob_name: str) -> str:
    image = get_blob("blueprints", blob_name)

    async def invoke_surveyor() -> str:
        message = Message(
            "user",
            [
                "Using the included image, find the title.",
                Content.from_data(data=image, media_type="image/png"),
            ],
        )

        async with DefaultAzureCredential() as credential:
            agent = get_surveyor_agent(credential)
            async with agent.client:
                response = await agent.run(message)
            return response.text

    return asyncio.run(invoke_surveyor())