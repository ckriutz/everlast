"""Run the durable agent worker against Azure Durable Task Scheduler."""

import os
import signal
import threading

from agent_framework_durabletask import DurableAIAgentWorker
from azure.identity import DefaultAzureCredential
from durabletask.azuremanaged.worker import DurableTaskSchedulerWorker
from everlast_config import require_env

from worker.agents.surveyor import surveyor
from worker.agents.labrador import labrador
from worker.agents.milton import milton
from worker.agents.notary_agent import notary

from worker.activities.milton_classify_page_activity import milton_classify_page_activity
from worker.activities.surveyor_extract_title_activity import surveyor_extract_title_activity
from worker.activities.labrador_extract_team_activity import labrador_extract_team_activity
from worker.activities.pull_notary_details_activity import pull_notary_details_activity

from worker.orchestrators.milton_orchestrator import milton_orchestrator
from worker.orchestrators.surveyor_orchestrator import surveyor_orchestrator
from worker.orchestrators.labrador_orchestrator import labrador_orchestrator
from worker.orchestrators.notary_team_details_orchestrator import notary_team_details_orchestrator



# Here is the location for the Durable Task Scheduler.
# With this endpoint, we can register agents and tasks with DTS.
# We also need the name of the Task Hub within the Durable Task Scheduler.
# Finally, the deployment mode. For some reason, it needs to be specified explicitly even if the default is used.
SCHEDULER_ENDPOINT = require_env("DURABLE_TASK_SCHEDULER_ENDPOINT")
TASKHUB = os.getenv("DURABLE_TASK_TASKHUB", "general")
DEPLOYMENT_MODE = os.getenv("DURABLE_TASK_DEPLOYMENT_MODE", "isolated_v2")


# This is the main entry point to DTS. This is the worker that will register agents and tasks and keep listening for work.
def main() -> None:
    """Register all agents and keep the durable worker running."""
    endpoint = SCHEDULER_ENDPOINT.removeprefix("https://").removeprefix("http://").removesuffix("/")
    use_local_emulator = endpoint.startswith(("localhost:", "127.0.0.1:"))

    # This entire project is a worker that listens for tasks, agents, etc to execute.
    # creating this worker here to listen for tasks.
    worker = DurableTaskSchedulerWorker(
        host_address=endpoint,
        taskhub=TASKHUB,
        token_credential=None if use_local_emulator else DefaultAzureCredential(),
        secure_channel=not use_local_emulator,
    )

    # First we add all the activites to the worker.
    worker.add_activity(milton_classify_page_activity)
    worker.add_activity(surveyor_extract_title_activity)
    worker.add_activity(labrador_extract_team_activity)
    worker.add_activity(pull_notary_details_activity)

    # Then, lets add all the orchestrators to the worker.
    worker.add_orchestrator(milton_orchestrator)
    worker.add_orchestrator(surveyor_orchestrator)
    worker.add_orchestrator(labrador_orchestrator)
    worker.add_orchestrator(notary_team_details_orchestrator)



    # Then, we create the agent worker so we can register the agents to it.
    # It builds upon the worker we created above.
    agent_worker = DurableAIAgentWorker(worker, deployment_mode=DEPLOYMENT_MODE)
    agent_worker.add_agent(milton)
    agent_worker.add_agent(surveyor)
    agent_worker.add_agent(labrador)
    agent_worker.add_agent(notary)


    # Now, we just start up the worker!
    print(f"Starting durable agent worker for task hub '{TASKHUB}'...")
    stop_event = threading.Event()

    def request_stop(signum: int, _frame: object) -> None:
        print(f"Received signal {signum}; stopping durable agent worker...")
        stop_event.set()
        if signum == signal.SIGINT:
            signal.signal(signal.SIGINT, signal.SIG_DFL)

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)

    agent_worker.start()
    try:
        while not stop_event.wait(0.5):
            pass
    finally:
        agent_worker.stop()
        print("Durable agent worker stopped.")


if __name__ == "__main__":
    main()