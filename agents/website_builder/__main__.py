from a2a.types import AgentCard, AgentSkill, AgentCapabilities
import click
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from agents.website_builder.agent_executer import WebsiteBuilderSimpleAgentExecutor
from a2a.server.apps import A2AStarletteApplication

import uvicorn
@click.command()
@click.option('--host', default='localhost', help='Host for the website builder agent.')
@click.option('--port', default=10000, help='Port for the website builder agent.')
def main(host: str, port: int):
    skill = AgentSkill(
        id="website_builder",
        name="Website Builder",
        description="A simple website builder agent that uses the MCP to create a basic website.",
        tags=["website", "builder", "mcp", "css", "html", "css", "javascript"],
        examples=[
            """Build a simple website with a header, footer, and a main content area.""",
            """Create a website with a navigation bar and a contact form.""",
            """Design a website with a gallery section and a blog.""",
        ],
    )

    agent_card = AgentCard(
        name="Website Builder",
        description="A simple website builder agent that uses the MCP to create a basic website.",
        skills=[skill],
        capabilities=AgentCapabilities(streaming=True),
        url=f"http://{host}:{port}",
        version="0.1.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
    )
    
    request_handler = DefaultRequestHandler(
        agent_executor=WebsiteBuilderSimpleAgentExecutor(),
        task_store=InMemoryTaskStore(),
    )
    
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler
    )
    
    uvicorn.run(server.build(), host=host, port=port)
    
if __name__ == "__main__":
    main()