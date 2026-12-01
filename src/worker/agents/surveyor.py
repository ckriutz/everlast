"""Microsoft Agent Framework agent for finding the project title in supplied documents."""

import os

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from azure.identity.aio import DefaultAzureCredential
from everlast_config import require_env

AZURE_OPENAI_BASE_URL = require_env("AZURE_OPENAI_BASE_URL")
AZURE_OPENAI_MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-6-luna")

INSTRUCTIONS = """
    Extract the overall project title, not the title of an individual drawing sheet.
    Read the supplied construction drawing image or document directly.

    On a cover or title sheet, look for the main project heading and the project
    name or title field in the title block, usually along the right or bottom edge.
    On other sheets, look for the project name in the title block, separate from
    the sheet title and ID. Use the title block to confirm the cover heading when
    both are visible. If the heading and an explicitly labeled project title field
    disagree, use the labeled field.

    Keep scope wording such as "INTERIOR BUILD-OUT" when it is visibly part of
    the same title, even on a separate line. Exclude standalone site addresses,
    firm names and logos, issue labels, drawing index entries, sheet IDs, and
    sheet titles such as "TITLE SHEET" or "FIRST FLOOR PLAN".

    Preserve the printed spelling, capitalization, and punctuation. Join lines
    that belong to the same title with a single space. Do not reconstruct
    unreadable words or infer a title from an address, logo, or filename.

    Return only the project title as plain text, without quotes or commentary.
    If no complete project title can be read reliably, return exactly:
    Title not found.
"""


def get_surveyor_agent(credential: DefaultAzureCredential) -> Agent:
    return Agent(
        client=OpenAIChatClient(
            base_url=AZURE_OPENAI_BASE_URL,
            model=AZURE_OPENAI_MODEL,
            credential=credential,
        ),
        name="surveyor",
        description="Given a document, finds the title of the project.",
        instructions=INSTRUCTIONS,
    )


surveyor = get_surveyor_agent(DefaultAzureCredential())
