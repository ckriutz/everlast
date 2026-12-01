"""These activities run Milton on a blueprint PNG stored in Blob storage, and returns the Milton classification result about the page."""

import asyncio

from agent_framework import Content, Message
from azure.identity.aio import DefaultAzureCredential
from durabletask import task

from worker.agents.milton import get_milton_agent
from worker.tools.azurite_blob import get_blob

# This is the DTS activity that performs the actual classification of the blueprint page.
# This gets registered in DTS and can be called by the orchestrator as an activity independently.
# To learn more: https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview?pivots=durable-task-sdks#activities
def milton_classify_page_activity(_context: task.ActivityContext, blob_name: str) -> str:
    # 2. Download the PNG after the scheduler hop, keeping bytes out of DTS input.
    image = get_blob("blueprints", blob_name)

    # This is whrere we define a function that will invoke the Milton agent asynchronously.
    async def invoke_milton() -> str:
        # 3. Attach the bytes to the real model-backed agent's message, not the durable proxy's text-only input.
        message = Message(
            "user",
            [
                "Gather the information about this blueprint page image.",
                Content.from_data(data=image, media_type="image/png"),
            ],
        )

        # 4. Use per-run resources and close them before this event loop exits.
        # This ensures that each run of the agent is isolated and cleans up credentials properly.
        async with DefaultAzureCredential() as credential:
            agent = get_milton_agent(credential)
            async with agent.client:
                response = await agent.run(message)
            return response.text

    # 5. DTS calls activities synchronously; wait for the async agent here so
    # DTS receives the result text rather than a coroutine.
    return asyncio.run(invoke_milton())
