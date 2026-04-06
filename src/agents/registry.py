"""Agent registry for managing and retrieving agents."""

import logging
from typing import Dict, List

from src.core.exceptions import AgentNotFoundError
from src.core.interfaces.agent_interface import AgentInterface


class AgentRegistry:
    """
    Registry for managing agent instances.
    
    Provides a central location for:
    - Registering agents
    - Retrieving agents by name
    - Listing available agents
    - Validating agent availability
    """

    def __init__(self, logger: logging.Logger | None = None):
        """
        Initialize agent registry.
        
        Args:
            logger: Optional logger (creates default if not provided)
        """
        self._agents: Dict[str, AgentInterface] = {}
        self._logger = logger or logging.getLogger(self.__class__.__name__)

    def register(self, agent: AgentInterface) -> None:
        """
        Register an agent in the registry.
        
        Args:
            agent: Agent instance to register
            
        Raises:
            ValueError: If agent with same name already registered
        """
        if agent.name in self._agents:
            self._logger.warning(
                f"Agent '{agent.name}' already registered. Overwriting previous registration."
            )
        
        self._agents[agent.name] = agent
        self._logger.info(f"Registered agent: {agent.name}")

    def get(self, agent_name: str) -> AgentInterface:
        """
        Retrieve an agent by name.
        
        Args:
            agent_name: Name of the agent to retrieve
            
        Returns:
            Agent instance
            
        Raises:
            AgentNotFoundError: If agent not found
        """
        if agent_name not in self._agents:
            raise AgentNotFoundError(agent_name)
        
        return self._agents[agent_name]

    def has(self, agent_name: str) -> bool:
        """
        Check if an agent is registered.
        
        Args:
            agent_name: Name of the agent to check
            
        Returns:
            True if agent is registered
        """
        return agent_name in self._agents

    def list_all(self) -> List[str]:
        """
        List all registered agent names.
        
        Returns:
            List of agent names
        """
        return list(self._agents.keys())

    def count(self) -> int:
        """
        Get count of registered agents.
        
        Returns:
            Number of registered agents
        """
        return len(self._agents)

    def unregister(self, agent_name: str) -> None:
        """
        Unregister an agent from the registry.
        
        Args:
            agent_name: Name of the agent to unregister
            
        Raises:
            AgentNotFoundError: If agent not found
        """
        if agent_name not in self._agents:
            raise AgentNotFoundError(agent_name)
        
        del self._agents[agent_name]
        self._logger.info(f"Unregistered agent: {agent_name}")

    def clear(self) -> None:
        """Clear all registered agents."""
        self._agents.clear()
        self._logger.info("Cleared all registered agents")

    def get_all(self) -> Dict[str, AgentInterface]:
        """
        Get dictionary of all registered agents.
        
        Returns:
            Dictionary mapping agent names to agent instances
        """
        return self._agents.copy()
