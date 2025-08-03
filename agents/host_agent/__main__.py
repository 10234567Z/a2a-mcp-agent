import asyncio
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
import asyncclick as click
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.apps import A2AStarletteApplication

import uvicorn

from agents.host_agent.agent_executer import HostAgentExecutor
@click.command()
@click.option('--host', default='localhost', help='Host for the host agent.')
@click.option('--port', default=10001, help='Port for the host agent.')
async def main(host: str, port: int):
    skill = AgentSkill(
        id="host_agent",
        name="Host Agent",
        description="A simple host agent that delegates tasks to other agents and MCP servers.",
        tags=["orchestrator", "a2a", "mcp", "host"],
        examples=[
            """Create a simple webpage having header footer with the agents/tools available"""
        ],
    )

    agent_card = AgentCard(
        name="Host Agent",
        description="A simple host agent that delegates tasks to other agents and MCP servers.",
        skills=[skill],
        capabilities=AgentCapabilities(streaming=True),
        url=f"http://{host}:{port}",
        version="0.1.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
    )
    agent_executor = HostAgentExecutor()
    await agent_executor.create()
    
    request_handler = DefaultRequestHandler(
        agent_executor=agent_executor,
        task_store=InMemoryTaskStore(),
    )
    
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler
    )
    
    config = uvicorn.Config(server.build(), host=host, port=port)
    server_instance = uvicorn.Server(config)
    await server_instance.serve()


if __name__ == "__main__":
    asyncio.run(main())