from infrahub_sdk import InfrahubClientSync, Config
from infrahub_sdk.node import InfrahubNodeSync
import settings

config = Config(
    address=f"http://{settings.INFRAHUB_HOST}:{settings.INFRAHUB_PORT}",
    api_token=settings.INFRAHUB_TOKEN
)

infrahub = InfrahubClientSync(config=config)