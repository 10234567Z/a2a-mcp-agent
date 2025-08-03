import json
from typing import AsyncIterable
from uuid import uuid4
from utilities.a2a.agent_connect import AgentConnector
from utilities.a2a.agent_discovery import AgentDiscovery
from utilities.common.file_loader import load_instructions_file
from google.adk.agents import LlmAgent
from google.adk import Runner
from google.adk.artifacts import InMemoryArtifactService
from google.adk.sessions import InMemorySessionService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.genai import types
from utilities.mcp.mcp_connect import MCPConnector
from google.adk.tools.function_tool import FunctionTool
import rprint
from dotenv import load_dotenv
load_dotenv()

class HostAgent:
    """
    Orchestrator Agent
    - Discover the A2A agent via discovery
    - Discover the MCP servers via MCP connectors and load the MCP tools
    - Routes the user query by picking the correct agent/tool
    """
    
    
    def __init__(self):
        self.system_instructions = load_instructions_file("agents/host_agent/instructions.txt")
        self.description = load_instructions_file("agents/host_agent/description.txt")
        self.MCPConnector = MCPConnector()
        self.AgentDiscovery = AgentDiscovery()
        self.agent = None
        self._user_id = "host_agent_user"
        self._runner = None
        
    async def create(self):
        self.agent = await self._build_agent()
        self._runner = Runner(
            app_name=self.agent.name,
            agent=self.agent,
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )
        
    async def _build_agent(self) -> LlmAgent:
        
        mcp_tools = await self.MCPConnector.get_tools()
        
        return LlmAgent(
            name="website_builder",
            description=self.description,
            instruction=self.system_instructions,
            model="gemini-2.5-flash",
            tools=[
                FunctionTool(self.delegate_task),
                FunctionTool(self.list_agents),
                *mcp_tools,
            ]
        )
    
    async def list_agents(self) -> list[dict]:
        """
        A2A tool: returns the list of agent card objects of registered agents
        
        Returns:
            list[AgentCard]: List of AgentCard objects representing the registered agents.
        """
        cards = await self.AgentDiscovery.list_agent_cards()
        
        return [cards.model_dump(exclude_none=True) for cards in cards]


    async def delegate_task(self, agent_name: str, message: str) -> str:
        cards = await self.AgentDiscovery.list_agent_cards()
        matched_card = None
        for card in cards:
            if card.name.lower() == agent_name.lower():
                matched_card = card
            elif getattr(card, "id", "").lower() == agent_name.lower():
                matched_card = card
        if matched_card is None:
            raise ValueError(f"No agent found with name or ID: {agent_name}")
        
        connector = AgentConnector(agent_card=matched_card)
        
        return await connector.send_task(message=message, session_id=str(uuid4()))

    async def invoke(self, query: str, session_id: str) -> AsyncIterable[dict]:
        """
        Invoke the agent
        Return a stream of updates back to the caller as the agent processes the query
        
        {
            'is_task_complete': bool, # Indicates if the task is complete
            'updates': str,          # Updates on the task progress
            'content': str,          # Final result if task is complete
        }
        """
        
        session = await self._runner.session_service.get_session(app_name=self.agent.name, session_id=session_id, user_id=self._user_id)
        
        if not session:
            session = await self._runner.session_service.create_session(
                app_name=self.agent.name,
                session_id=session_id,
                user_id=self._user_id,
            )
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=query)]
        )
        
        async for event in self._runner.run_async(
            user_id=self._user_id,
            session_id=session_id,
            new_message=user_content
        ):
                    
            self.print_json_response(event, "================= NEW EVENT =================")
            print("Event is_final_response:", event.is_final_response())
            
            if event.is_final_response():
                final_response = ""
                if event.content and event.content.parts and event.content.parts[-1].text:
                    final_response = event.content.parts[-1].text
                yield {
                    'is_task_complete': True,
                    'content': final_response
                }
            else:
                yield {
                    'is_task_complete': False,
                    'updates': "Agent is processing your request..."
                }
    
    def print_json_response(self, event, header="Event"):
        print(header)
        try:
            print(json.dumps(event.__dict__, default=str, indent=2))
        except Exception:
            print(str(event))
        
