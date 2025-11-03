from fastapi import FastAPI
import asyncio
from temporalio.client import Client
from workflows import ConfigureBGPPeerWorkflow
from infrahub import infrahub
from infrahub_sdk.node import InfrahubNodeSync
import settings



app = FastAPI()

@app.post("/webhooks")
async def receive_webhook(payload: dict):
    """
    Endpoint to recieve webhooks from Infrahub
    """

    # Print the contents of the payload to assess data recieved
    print(f"Webhook received: {payload}")

    # Use asyncio to call a separate function so we don't end up holding a TCP/HTTP session with Infrahub open for ages
    asyncio.create_task(handle_async_webhook(payload))
    print("Webhook processing initiated.")

    # Return a dict so FastAPI can end the session with Infrahub
    return {"status": "received"}

async def handle_async_webhook(payload: dict):
    """
    Function to async handle the collection of data and running the workflow decoupled from FastAPI
    """

    # Grab some basic info from the Infrahub webhook payload
    kind: str = payload['data']['kind']
    node_id: str = payload['data']['node_id']
    event: str = payload['event']


    # Look for BGP Session webhooks
    if kind == "RoutingBGPSession":


        # Only care about updated and created. Deleted is not covered in this demo
        if event in ["infrahub.node.updated", "infrahub.node.created"]:

            # Use the Infrahub SDK to pull the full details of the BGP session in the webhook
            bgp_session_node: InfrahubNodeSync = infrahub.get(
                kind=kind,
                id=node_id,
                prefetch_relationships=True,
            )

            device_id: str = str(bgp_session_node.device.id)
            peer_ip: str = str(bgp_session_node.remote_ip.peer.address.value).split("/")[0]
            peer_asn: int = int(bgp_session_node.remote_as.peer.asn.value)
            vrf_name: str = str(bgp_session_node.vrf.peer.name.value)

            print(f"Fetching device node with ID: {device_id}")

            device_node: InfrahubNodeSync = infrahub.get(
                kind="DcimDevice",
                id=device_id,
                prefetch_relationships=True,
            )

            device_name: str = str(device_node.name.value)
            device_ip: str = str(device_node.primary_address.peer.address.value).split("/")[0]

            # Start the Temporal Workflow for configuring a BGP Session

            client = await Client.connect(f"{settings.TEMPORAL_HOST}:{settings.TEMPORAL_PORT}")

            # Start the workflow with arguments passed via 'args'
            handle = await client.start_workflow(
                ConfigureBGPPeerWorkflow.run,
                args=[device_ip, "admin", "NokiaSrl1!", peer_ip, peer_asn, vrf_name, node_id],
                id=f"bgp-peer-setup-{device_name}-{peer_ip}",
                task_queue="bgp-task-queue",
            )

            print(f"Started workflow {handle.id}")

            # Wait for and print workflow result
            result = await handle.result()
            print(result)

