# Temporal, FastAPI and Infrahub Network Automation Demo
This repo contains a simple demo of how to combine Temporal, FastAPI and Infrahub to configure BGP peers on Nokia SR Linux.

## Build the Environment

This demo was created and tested on Ubuntu 24.04. You might need to adapt it to run on other OSes.

**Software Used**
- Docker
- Container Lab
- UV

**Set up Temporal**

Deploy Temporal using docker compose by cloning the following repo and running `docker compose up -d`

https://github.com/temporalio/docker-compose

**Set up ContainerLab**

Install ContainerLab as per the instructions here: https://containerlab.dev/install/

Once installed, navigate to this repository and deploy `bgp_lab.clab.yml`

When the devices have started, they'll need some base config for the lab to work correctly. SSH into the two lab devices and apply the following commands:

RTR-1:
```
enter candidate
set interface ethernet-1/1 admin-state enable
set interface ethernet-1/1 subinterface 1 admin-state enable
set interface ethernet-1/1 subinterface 1 ipv4 address 10.44.1.1/30

set network-instance VRF-A admin-state enable
set network-instance VRF-A interface ethernet-1/1.1
set network-instance VRF-A protocols bgp admin-state enable
set network-instance VRF-A protocols bgp autonomous-system 101
set network-instance VRF-A protocols bgp router-id 1.1.1.1
set network-instance VRF-A protocols bgp afi-safi ipv4-unicast admin-state enable
commit now
```

RTR-2:
```
enter candidate
set interface ethernet-1/1 admin-state enable
set interface ethernet-1/1 subinterface 1 admin-state enable
set interface ethernet-1/1 subinterface 1 ipv4 address 10.44.1.2/30

set network-instance VRF-A admin-state enable
set network-instance VRF-A interface ethernet-1/1.1
set network-instance VRF-A protocols bgp admin-state enable
set network-instance VRF-A protocols bgp autonomous-system 102
set network-instance VRF-A protocols bgp router-id 2.2.2.2
set network-instance VRF-A protocols bgp afi-safi ipv4-unicast admin-state enable
commit now
```

**Set up Infrahub**

Deploy Infrahub using the instructions here: https://docs.infrahub.app/guides/installation
Personally, I used the Docker Compose option, but any will do.

Install the example schema-library provided by OpsMill, again using the instructions here:
https://docs.infrahub.app/schema-library

You will need install both the Base as well the Extensions.

Once installed, you will need to use the Infrahub UI to create two network devices, ensuring the management IPs are configured as per the containers deployed using ContainerLab. You can use the command `containerlab inspect` to find the IP addresses assigned to each device.

You'll need to generate a token from your account settings to place in the `settings.py` file. This can be the same token you used when installing the schema via infrahubctl.

Lastly, you'll need to create a standard webhook with the settings:
- URL: http://host.docker.internal:8001/webhooks
- Event type: all
- Node Kind: \<blank>
- Shared key: *Anything, we don't use it in this demo*
- Validate certificates: False

**Set up Virtual Environment**

Make sure you have installed UV: https://docs.astral.sh/uv/

Navigate to this repository and run command `uv sync`. This will create a virtual environment with all the required packages for this demo to run.

**Settings**

Modify the `settings.py` file to reflect your environment. It's populated with assumed defaults so it might not need changing, but worth checking.

# Run the Demo

**Start FastAPI**

In a terminal window, navigate to this repository and run command `uv run fastapi dev api.py --port 8001 --host 0.0.0.0`

**Start Temporal Worker**

In another terminal window navigate to the repositiory and run command `uv run worker.py`

**Trigger Webhook**

Everything is set up to start the demo! In Infrahub, navigate to the BGP Session table and create two BGP peers from RTR-1 and RTR-2 using the correct ASNs and interface IP addresses.

