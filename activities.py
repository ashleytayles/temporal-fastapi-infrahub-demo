from temporalio import activity
from typing import Union
import requests

from infrahub import infrahub
from infrahub_sdk.node import InfrahubNodeSync

@activity.defn
async def configure_bgp_neighbor(host: str, username: str, password: str, neighbor_ip: str, remote_as: Union[str, int], vrf: str):
    """
    Configure global BGP and a BGP neighbor on SR Linux via JSON-RPC.
    """
    url = f"https://{host}/jsonrpc"

    commands: list = [
        "enter candidate",
        f'set /network-instance {vrf} protocols bgp group {neighbor_ip} peer-as {remote_as}',
        f"set /network-instance {vrf} protocols bgp neighbor {neighbor_ip} peer-group {neighbor_ip}",
        f"set /network-instance {vrf} protocols bgp neighbor {neighbor_ip} admin-state enable",
        "commit now"
    ]

    payload: dict = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "cli",
        "params": {"commands": commands},
    }

    try:
        response: requests.Response = requests.post(
            url,
            auth=(username, password),
            json=payload,
            verify=False,
            timeout=15,
        )
        response.raise_for_status()
    except Exception as e:
        raise RuntimeError(f"Failed to reach SR Linux JSON-RPC API: {e}")

    data: dict = response.json()
    if "error" in data:
        raise RuntimeError(f"BGP configuration failed: {data['error']}")

    return f"Configured neighbor {neighbor_ip} (remote-as {remote_as}) on {host}"


@activity.defn
async def check_bgp_neighbor_state(host: str, username: str, password: str, neighbor_ip: str, vrf: str):
    """
    Check if BGP neighbor is established via JSON-RPC.
    """
    url: str = f"https://{host}/jsonrpc"
    payload: dict = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "cli",
        "params": {
            "commands": [f"show network-instance {vrf} protocols bgp neighbor {neighbor_ip} | as json"]
        },
    }

    try:
        response: requests.Response = requests.post(
            url,
            auth=(username, password),
            json=payload,
            verify=False,
            timeout=10,
        )
        response.raise_for_status()
    except Exception as e:
        raise RuntimeError(f"Failed to reach SR Linux JSON-RPC API: {e}")

    data: dict = response.json()
    if data.get("result", []) != [{}]:
        print(data)
        status: str = data["result"][0]["neighbor summary"][0]['state'][0]["State"]
        if status == "established":
            return True
        else:
            return False

    else:
        raise RuntimeError(f"Failed to get BGP neighbor state for {neighbor_ip}")

@activity.defn
async def update_infrahub_bgp_session_state(bgp_session_id: str, state: str):

    bgp_session_node: InfrahubNodeSync = infrahub.get(
        kind="RoutingBGPSession",
        id=bgp_session_id,
        prefetch_relationships=True,
    )

    bgp_session_node.status.value = state

    bgp_session_node.save()

