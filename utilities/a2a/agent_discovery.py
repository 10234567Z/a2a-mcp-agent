import asyncio
import json
import os

from a2a.types import AgentCard
from a2a.client import A2ACardResolver, A2AClient
import httpx


class AgentDiscovery:
    """
    Discovers A2A agents by reading a registery file of URLs and querying
    each one's /.well known agent.json endpoint to retrieve an agent
    card.
    
    Attributes:
        registry_file (str): Path to the agent registry file.
        base_urls (List[str]): List of base URLs for A2A agents.
    """
    
    
    def __init__(self, registery_file: str = None):
        """
        Initialize the AgentDiscovery
        
        Args:
            registry_file (str): Path to the agent registry file.
                defaults to 'utilities/a2a/agent_registery.json'.
        """
        
        if registery_file:
            self.registry_file = registery_file
        else:
            self.registry_file = os.path.join(
                os.path.dirname(__file__),
                "agent_registry.json"
            )
        self.base_urls = self._load_registry()
        
    def _load_registry(self) -> list[str]:
        """
        Load the agent registry from the specified file.
        
        Returns:
            List[str]: List of base URLs for A2A agents.
        """
        try:
            with open(self.registry_file, "r") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError(f"Invalid registry file format: {self.registry_file}")
            return data
        except FileNotFoundError:
            print(f"Registry file not found: {self.registry_file}")
            return []
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error loading registry file: {e}")
            return []

    async def list_agent_cards(self) -> list[AgentCard]:
        """
        List all agent cards by querying each agent's /.well-known/agent.json endpoint.

        Returns:
            List[AgentCard]: List of agent cards.
        """
        agent_cards : list[AgentCard] = [] 
        async with httpx.AsyncClient(timeout=300.0) as httpx_client:
            for base_url in self.base_urls:
                resolver = A2ACardResolver(
                    base_url=base_url.rstrip('/'),
                    httpx_client=httpx_client
                )
                card = await resolver.get_agent_card()
                agent_cards.append(card)
                
        return agent_cards
        
        