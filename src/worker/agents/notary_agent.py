"""Microsoft Agent Framework agent for finding the project title in supplied documents."""

import os

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from azure.identity.aio import DefaultAzureCredential
from everlast_config import require_env

from worker.tools.blueprint_image import get_blueprint_image
from worker.tools.check_expiration import check_expiration

AZURE_OPENAI_BASE_URL = require_env("AZURE_OPENAI_BASE_URL")
AZURE_OPENAI_MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-6-luna")

INSTRUCTIONS = """
    Verify the professional credentials and sheet responsibilities shown on a
    construction drawing page.

    You will receive a blueprint blob name., an as_of date, and optionally a JSON
    array of project team records from another agent. First call
    get_blueprint_image with the exact blob name and read the returned image.
    If retrieval fails, report the failure rather than inventing details.

    1. For each firm in the project team or contact section, find:
       - the design firm license number and its expiration date, if printed
       - the sheet series the firm is responsible for (for example "S SHEETS"
         or "M, P, MG, F, E SHEETS"); return these as a list of prefixes
    2. Find every professional seal or stamp. Read the license holder's name,
       license number, license type, issuing state, and expiration date. Link
       each seal to the firm whose section it appears in.
    3. If team records were supplied, match firms by organization name. Use the
       records to confirm names, but take credential details only from the page.
    4. For every expiration date you find, call check_expiration with that date
       and the supplied as_of date. Use the tool result as the status; do not
       calculate dates yourself.
    5. Copy license numbers, names, and dates exactly as printed. Use null for
       missing or unreadable values. Do not infer an expiration date or a
       responsibility that is not printed.

    Return only a JSON array, one record per firm, in order of appearance:
    - organization: string or null
    - role: string or null
    - firm_license_number: string or null
    - firm_license_expires: string or null
    - firm_license_status: "valid", "expiring_soon", "expired", or "unknown"
    - responsible_sheet_prefixes: array of strings
    - seals: array of objects with holder_name, license_number, license_type,
      state, expires, and status (same values as firm_license_status)
    - notes: one short sentence about anything a reviewer should check

    If no credentials are found, return [].
"""


def get_notary_agent(credential: DefaultAzureCredential) -> Agent:
    return Agent(
        client=OpenAIChatClient(
            base_url=AZURE_OPENAI_BASE_URL,
            model=AZURE_OPENAI_MODEL,
            credential=credential,
        ),
        name="notary",
        description="Given a document, finds the title of the project.",
        instructions=INSTRUCTIONS,
        tools=[get_blueprint_image, check_expiration]
    )


notary = get_notary_agent(DefaultAzureCredential())
