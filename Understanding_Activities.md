# Understanding Durable Task Activity in Azure Durable Task
**A Durable Task activity is a single unit of work in a durable workflow that the orchestrator schedules to run, and which can be retried, persisted, and resumed automatically if the process is interrupted.**
[Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)

### Role in the Durable Task Model
In the Durable Task programming model, your workflow is built from three main components:
- Orchestrator – coordinates the workflow logic, schedules activities, and handles results.
- Activity – performs one specific task (e.g., call an API, process data, update a database).
- Entity – manages a small piece of state.

[Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)

An activity is the “do the work” part. It is registered with the Durable Task worker (or Azure Functions Durable extension) and invoked by the orchestrator. Activities are stateless in terms of orchestration state — they just execute their logic and return results.

### Key Characteristics
- Single unit of work: Each activity does one logical step in the workflow. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)
- Triggered by orchestrator: The orchestrator calls the activity via the Durable Task context.
- Fault-tolerant: If an activity fails, the orchestrator can retry it automatically [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/what-is-durable-task)
- Persistent state: The Durable Task runtime records the history of completed activities so the workflow can resume from the last successful step after a crash or restart. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/what-is-durable-task)
- Deterministic: Orchestrator code must be deterministic; activities themselves are just code that runs to completion. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)

### How It Works
1. Define the activity – Write a class or function that implements the work you want to do.
2. Register it – Tell the Durable Task worker (or Azure Functions Durable extension) about the activity.
3. Schedule it – The orchestrator calls the activity via the durable context, passing in any needed inputs.
4. Execution & persistence – The activity runs, its result is stored, and the workflow history is updated.
5. Recovery – If the orchestrator or worker restarts, the runtime replays the history and resumes from the last completed activity. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/what-is-durable-task)

### Example

```csharp
public class ProcessOrderActivity
{
    public string Process(string orderId)
    {
        // Business logic: e.g., validate order, call payment API
        return $"Order {orderId} processed successfully";
    }
}
```

The orchestrator might call:

```csharp
var result = await context.CallActivityAsync("ProcessOrderActivity", orderId);
```

### When to Use
Use durable activities when:

- You need long-running workflows that can recover from interruptions. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/what-is-durable-task)
- You want automatic retry and state persistence without building your own retry/state logic.
- You need to coordinate multiple steps across services or machines.

**In short:** A durable task activity is the executable “task” in a durable workflow, scheduled and managed by the orchestrator, with the Durable Task runtime ensuring it can be retried and resumed reliably. [Microsoft Learn](https://learn.microsoft.com/en-us/azure/durable-task/common/programming-model-overview)