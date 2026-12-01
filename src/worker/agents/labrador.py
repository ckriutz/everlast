"""Microsoft Agent Framework agent for finding project team details in supplied documents."""

import os

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from azure.identity.aio import DefaultAzureCredential
from everlast_config import require_env
from worker.tools.blueprint_image import get_blueprint_image

AZURE_OPENAI_BASE_URL = require_env("AZURE_OPENAI_BASE_URL")
AZURE_OPENAI_MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-6-luna")

INSTRUCTIONS = """
    Extract the project team and contact information from the supplied construction drawing.
    When given a blob name instead of an image, first call get_blueprint_image with that
    exact name and read the returned image. If retrieval fails, report the failure
    rather than inventing details.

    Start with the cover or title sheet. Look for sections labeled PROJECT TEAM,
    PROJECT DIRECTORY, CONSULTANTS, or CONTACT INFORMATION. On other pages,
    use title blocks only when they clearly identify a project team member or firm.
    If the PDF is scanned or the text layer is unreliable, read the rendered page.
    Use the visual layout to associate each role, firm, and contact with the correct
    entry, especially when the directory has multiple columns.

    - Copy role labels, organization names, contact names, phone numbers, emails,
    and mailing addresses as printed. Keep phone extensions when shown.
    - Return one record per role, organization, and named contact. If an entry
    lists only a firm or a role, keep it and set the missing fields to null.
    - Include only details explicitly associated with that entry. Do not treat
    the project site address as a contact address, infer an email from a
    company domain, or assign a nearby phone number to an unlabeled contact.
    - Ignore professional seals, license numbers, and signature blocks unless
    the same information is separately listed as a project team entry.
    - Use null for missing or unreadable values. Merge repeated entries only
    when they clearly refer to the same role, organization, and contact.
    Keep all source references for merged entries. If sources show conflicting
    contact details, keep the entries separate rather than guessing.

    Return only a JSON array, in order of first appearance. Each record must
    have these fields:
    - role: string or null
    - organization: string or null
    - contact_name: string or null
    - phone: string or null
    - email: string or null
    - mailing_address: string or null
    - sources: array of objects with page_number (1-based), sheet_id
    (string or null), and section (the printed heading or "title_block")

    If no project team entries are found, return [].
"""


def get_labrador_agent(credential: DefaultAzureCredential) -> Agent:
    return Agent(
        client=OpenAIChatClient(
            base_url=AZURE_OPENAI_BASE_URL,
            model=AZURE_OPENAI_MODEL,
            credential=credential,
        ),
        name="labrador",
        description="Finds project team details that appear in user-provided documents.",
        instructions=INSTRUCTIONS,
        tools=[get_blueprint_image],
    )


labrador = get_labrador_agent(DefaultAzureCredential())
