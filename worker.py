# worker.py
import asyncio
from temporalio.worker import Worker
from temporalio.client import Client
from workflows import ConfigureBGPPeerWorkflow
import activities
import settings

async def main():
    # Connect to Temporal
    client = await Client.connect(f"{settings.TEMPORAL_HOST}:{settings.TEMPORAL_PORT}")

    # Start a worker to poll the "bgp-task-queue" queue and list the avaliable activities
    worker = Worker(
        client,
        task_queue="bgp-task-queue",
        workflows=[ConfigureBGPPeerWorkflow],
        activities=[
            activities.configure_bgp_neighbor,
            activities.check_bgp_neighbor_state,
            activities.update_infrahub_bgp_session_state
        ],
    )

    print("Worker started. Listening on task queue: bgp-task-queue")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
