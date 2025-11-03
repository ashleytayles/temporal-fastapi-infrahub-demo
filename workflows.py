from datetime import timedelta
from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from activities import configure_bgp_neighbor, check_bgp_neighbor_state, update_infrahub_bgp_session_state

@workflow.defn
class ConfigureBGPPeerWorkflow:
    @workflow.run
    async def run(self, host, username, password, neighbor_ip, remote_as, vrf, bgp_session_id):

        # Step 1: Configure the BGP neighbor
        await workflow.execute_activity(
            configure_bgp_neighbor,
            args=[host, username, password, neighbor_ip, remote_as, vrf],
            schedule_to_close_timeout=timedelta(seconds=10),
        )

        # Step 2: Wait for neighbor to come up
        is_up: bool = False
        while not is_up:
            is_up = await workflow.execute_activity(
                check_bgp_neighbor_state,
                args=[host, username, password, neighbor_ip, vrf],
                schedule_to_close_timeout=timedelta(seconds=10),
            )
            if not is_up:
                workflow.logger = f"BGP peer {neighbor_ip}, AS{remote_as} is still down..."
                await workflow.sleep(10)


        workflow.logger = f"BGP peer {neighbor_ip}, AS{remote_as} is now established"

        # Step 3: Mark BGP Session in Infrahub as active
        await workflow.execute_activity(
            update_infrahub_bgp_session_state,
            args=[bgp_session_id, "active"],
            schedule_to_close_timeout=timedelta(seconds=15)
        )

        workflow.logger = f"Infrahub session {bgp_session_id} updated"
