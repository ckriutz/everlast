"""Microsoft Agent Framework agent for extracting page information from construction drawing PDFs."""

import os

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from azure.identity.aio import DefaultAzureCredential
from everlast_config import require_env

# Start by indicating where we can find the Azure OpenAI service and which model to use.
# Some agents are fine with simpler models, others need a more capable model for complex tasks.
AZURE_OPENAI_BASE_URL = require_env("AZURE_OPENAI_BASE_URL")
AZURE_OPENAI_MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-6-luna")

# Now, build out the instructions that guide the agent on what to do.
# Prefer the instruction inside the agent so we can keep the guidance close to the agent's logic and make it easier to update.
INSTRUCTIONS = """
    Identify what each supplied construction drawing page is.
    Return one record per supplied page, in input order.

    1. Find the page's own title block, usually along the right or bottom edge.
    Extract its sheet ID and sheet title exactly as printed. If the PDF is
    scanned or the text layer is unreliable, read the rendered page image.
    2. Classify the sheet's primary purpose using its title and visible content.
    Use a short snake_case label, such as title_sheet, general_notes,
    demolition_plan, floor_plan, reflected_ceiling_plan, roof_plan,
    elevation, section, detail_sheet, schedule, lighting_plan, or
    specifications. Use a more specific label when the evidence supports it.
    3. Identify the discipline separately from the sheet type. Use the title
    and page content as primary evidence; treat the sheet ID prefix as a
    clue, not proof.
    4. Do not mistake a drawing-index entry, a view title, or a callout to
    another sheet for this page's title or ID. If this page's title or ID
    is missing or unreadable, return null for that field. You may still
    classify the page from its visible content. If the type cannot be
    determined, use "unknown". If several purposes are equally prominent,
    use "mixed_sheet".

    Return only a JSON array with these fields for each page:
    - page_number: 1-based position in the supplied pages
    - sheet_id: string or null
    - sheet_title: string or null
    - sheet_type: string
    - discipline: string or null
    - evidence: one short sentence citing the visible clues for the classification
"""

# This function returns a configured agent instance ready to do work.
# In the case of milton, it extracts page information from construction drawings using the specified Azure OpenAI model.
def get_milton_agent(credential: DefaultAzureCredential) -> Agent:
    return Agent(
        client=OpenAIChatClient(
            base_url=AZURE_OPENAI_BASE_URL,
            model=AZURE_OPENAI_MODEL,
            credential=credential,
        ),
        name="milton",
        description="Extracts page information from construction drawings.",
        instructions=INSTRUCTIONS,
    )

# Create a default instance of the Milton agent using the default Azure credential.
milton = get_milton_agent(DefaultAzureCredential())
