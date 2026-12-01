"""These tasks run Milton on a blueprint PNG stored in Blob storage, and returns the Milton classification result about the page."""

from collections.abc import Generator

from durabletask import task

from worker.agents.milton import get_milton_agent
from worker.activities.milton_classify_page_activity import milton_classify_page_activity
from worker.tools.azurite_blob import get_blob


# This is the DTS orchestrator function that schedules the Milton classification activity.
# It takes the orchestration context and the blob name as input, and returns the Milton classification result as a string.
# We want to run this as an orchestrator because the actual classification involves I/O and model calls, which should be handled in activities rather than directly in the orchestrator.
# In this case there is only one activity - classifying the blueprint page.
# We could execure more than one activity inside the orchestrator if needed.
# Keep in mind this task isn't calling the milton_classify_page function directly; it schedules it as an activity in DTS.
# Remember - Orchestrator code must be deterministic.
# To learn more: https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview?pivots=durable-task-sdks#orchestrators
def milton_orchestrator(context: task.OrchestrationContext, blob_name: str) -> Generator[task.Task[str], str, str]:
    # 1. Schedule the activity with just the blob name.
    # The orchestrator can replay, so storage and model calls must happen in the activity, not here.
    return (yield context.call_activity(milton_classify_page_activity, input=blob_name))