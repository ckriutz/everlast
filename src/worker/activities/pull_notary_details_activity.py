"""Activity that invokes the Notary agent with a blueprint blob name, as_of date, and team records."""

import asyncio

from agent_framework import Message
from azure.identity.aio import DefaultAzureCredential
from durabletask import task

from worker.agents.notary_agent import get_notary_agent


def pull_notary_details_activity(_context: task.ActivityContext, payload: dict[str, str]) -> str:
    blob_name = payload["blob_name"]
    as_of = payload["as_of"]
    team_details = payload.get("team_details", "")

    async def invoke_notary() -> str:
        prompt = (
            f"Blueprint blob name: {blob_name}\n"
            f"As of date: {as_of}\n\n"
            f"Project team records:\n{team_details}"
        )
        message = Message("user", [prompt])

        async with DefaultAzureCredential() as credential:
            agent = get_notary_agent(credential)
            async with agent.client:
                response = await agent.run(message)
            return response.text

    return asyncio.run(invoke_notary())