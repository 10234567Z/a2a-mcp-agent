import asyncio
from uuid import uuid4
import asyncclick as click
import httpx
from a2a.types import AgentCard
from a2a.client import A2ACardResolver
from utilities.a2a.agent_connect import AgentConnector




@click.command()
@click.option("--agent", default="http://localhost:10001", help="URL of the A2A agent to connect to.")
@click.option("--session", default=0, help="Session ID for the A2A agent.")
async def cli(agent: str, session: str):
    """
    CLI to send user messages to an A2A agent using an A2A client and display responses.
    """

    session_id = uuid4() if not str(session) == "0" else session
    
    while True:
        prompt = click.prompt("\nEnter your prompt, Type :q or quit() to exit\n")

        if prompt.strip().lower() in [":q", "quit()"]:
            break
        
        cards: AgentCard = None
        
        async with httpx.AsyncClient(timeout=300.0) as httpx_client:
            resolver = A2ACardResolver(
                base_url=agent.rstrip('/'),
                httpx_client=httpx_client
            )
            card = await resolver.get_agent_card()
            cards = card

        connector = AgentConnector(agent_card=cards)

        response =  await connector.send_task(message=prompt, session_id=session_id)
        
        print(f"\nResponse from agent:\n{response}\n")
    
if __name__ == "__main__":
    asyncio.run(cli())  # Run the CLI asynchronously
