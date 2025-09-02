#!/usr/bin/env python3
"""
Agentic Core System - Standalone autonomous agent
Capabilities: Planning, Tool Usage, Decision Making, Learning
"""

import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgentState(Enum):
    """Agent operational states"""
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    LEARNING = "learning"
    ERROR = "error"

class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Tool:
    """Represents a tool/function the agent can use"""
    name: str
    description: str
    function: Callable
    parameters: Dict[str, Any]
    required_params: List[str]
    return_type: str
    
    def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters"""
        try:
            # Validate required parameters
            missing_params = [param for param in self.required_params if param not in kwargs]
            if missing_params:
                raise ValueError(f"Missing required parameters: {missing_params}")
            
            # Execute the function
            result = self.function(**kwargs)
            logger.info(f"Tool {self.name} executed successfully")
            return result
        except Exception as e:
            logger.error(f"Tool {self.name} execution failed: {e}")
            raise

@dataclass
class Task:
    """Represents a task the agent needs to accomplish"""
    id: str
    description: str
    priority: TaskPriority
    status: str
    created_at: datetime
    dependencies: List[str]
    tools_needed: List[str]
    expected_outcome: str
    context: Dict[str, Any]

@dataclass
class Plan:
    """Represents an execution plan for complex tasks"""
    id: str
    goal: str
    tasks: List[Task]
    estimated_duration: int
    success_criteria: List[str]
    fallback_plans: List[str]

class Memory:
    """Agent memory system for learning and context"""
    
    def __init__(self):
        self.short_term: List[Dict[str, Any]] = []
        self.long_term: Dict[str, Any] = {}
        self.learned_patterns: List[Dict[str, Any]] = []
        self.user_preferences: Dict[str, Any] = {}
    
    def add_memory(self, memory_type: str, content: Dict[str, Any]):
        """Add new memory"""
        timestamp = datetime.now().isoformat()
        memory_entry = {
            "content": content,
            "timestamp": timestamp,
            "type": memory_type
        }
        
        if memory_type == "short_term":
            self.short_term.append(memory_entry)
            # Keep only last 100 short-term memories
            if len(self.short_term) > 100:
                self.short_term = self.short_term[-100:]
        else:
            self.long_term[timestamp] = memory_entry
    
    def search_memories(self, query: str, memory_type: str = "all") -> List[Dict[str, Any]]:
        """Search memories by query"""
        results = []
        
        if memory_type in ["all", "short_term"]:
            for memory in self.short_term:
                if query.lower() in str(memory["content"]).lower():
                    results.append(memory)
        
        if memory_type in ["all", "long_term"]:
            for memory in self.long_term.values():
                if query.lower() in str(memory["content"]).lower():
                    results.append(memory)
        
        return results

class ToolRegistry:
    """Registry for all available tools"""
    
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
    
    def register_tool(self, tool: Tool):
        """Register a new tool"""
        self.tools[tool.name] = tool
        logger.info(f"Tool registered: {tool.name}")
    
    def get_tool(self, tool_name: str) -> Optional[Tool]:
        """Get a tool by name"""
        return self.tools.get(tool_name)
    
    def list_tools(self) -> List[str]:
        """List all available tools"""
        return list(self.tools.keys())
    
    def search_tools(self, query: str) -> List[Tool]:
        """Search tools by description"""
        matching_tools = []
        query_lower = query.lower()
        
        for tool in self.tools.values():
            if query_lower in tool.description.lower():
                matching_tools.append(tool)
        
        return matching_tools

class PlanningEngine:
    """Engine for creating execution plans"""
    
    def __init__(self, tool_registry: ToolRegistry):
        self.tool_registry = tool_registry
    
    def create_plan(self, goal: str, context: Dict[str, Any]) -> Plan:
        """Create an execution plan for a goal"""
        plan_id = str(uuid.uuid4())
        
        # Analyze goal and break into tasks
        tasks = self._break_down_goal(goal, context)
        
        # Estimate duration
        estimated_duration = sum(len(task.tools_needed) * 2 for task in tasks)
        
        # Define success criteria
        success_criteria = self._define_success_criteria(goal)
        
        plan = Plan(
            id=plan_id,
            goal=goal,
            tasks=tasks,
            estimated_duration=estimated_duration,
            success_criteria=success_criteria,
            fallback_plans=[]
        )
        
        logger.info(f"Created plan {plan_id} for goal: {goal}")
        return plan
    
    def _break_down_goal(self, goal: str, context: Dict[str, Any]) -> List[Task]:
        """Break down a goal into executable tasks"""
        tasks = []
        
        # Enhanced task breakdown logic
        goal_lower = goal.lower()
        
        # For questions about system/process/backend, use LLM tool
        if any(word in goal_lower for word in ["backend", "process", "system", "architecture", "how", "what", "explain", "describe"]):
            tasks.append(Task(
                id=str(uuid.uuid4()),
                description="Analyze and explain the requested information",
                priority=TaskPriority.HIGH,
                status="pending",
                created_at=datetime.now(),
                dependencies=[],
                tools_needed=["llm_tool"],
                expected_outcome="Comprehensive explanation provided",
                context=context
            ))
        
        # For search requests
        elif "search" in goal_lower:
            tasks.append(Task(
                id=str(uuid.uuid4()),
                description="Search for relevant information",
                priority=TaskPriority.MEDIUM,
                status="pending",
                created_at=datetime.now(),
                dependencies=[],
                tools_needed=["llm_tool"],
                expected_outcome="Relevant information found",
                context=context
            ))
        
        # For analysis requests
        elif "analyze" in goal_lower:
            tasks.append(Task(
                id=str(uuid.uuid4()),
                description="Analyze collected information",
                priority=TaskPriority.HIGH,
                status="pending",
                created_at=datetime.now(),
                dependencies=[tasks[-1].id] if tasks else [],
                tools_needed=["file_tool"],
                expected_outcome="Analysis completed",
                context=context
            ))
        
        # Default fallback for any other requests
        if not tasks:
            tasks.append(Task(
                id=str(uuid.uuid4()),
                description="Process the user request",
                priority=TaskPriority.MEDIUM,
                status="pending",
                created_at=datetime.now(),
                dependencies=[],
                tools_needed=["llm_tool"],
                expected_outcome="Request processed successfully",
                context=context
            ))
        
        return tasks
    
    def _define_success_criteria(self, goal: str) -> List[str]:
        """Define success criteria for a goal"""
        criteria = []
        
        if "search" in goal.lower():
            criteria.append("Relevant information found")
            criteria.append("Search results are comprehensive")
        
        if "analyze" in goal.lower():
            criteria.append("Analysis is complete")
            criteria.append("Insights are actionable")
        
        return criteria

class ExecutionEngine:
    """Engine for executing planned tasks"""
    
    def __init__(self, tool_registry: ToolRegistry):
        self.tool_registry = tool_registry
        self.execution_history: List[Dict[str, Any]] = []
    
    async def execute_plan(self, plan: Plan) -> Dict[str, Any]:
        """Execute a complete plan"""
        results = {
            "plan_id": plan.id,
            "status": "executing",
            "task_results": [],
            "overall_success": True,
            "errors": []
        }
        
        logger.info(f"Executing plan {plan.id}")
        
        for task in plan.tasks:
            try:
                task_result = await self._execute_task(task)
                results["task_results"].append(task_result)
                
                if not task_result["success"]:
                    results["overall_success"] = False
                    results["errors"].append(task_result["error"])
                
            except Exception as e:
                error_result = {
                    "task_id": task.id,
                    "success": False,
                    "error": str(e),
                    "output": None
                }
                results["task_results"].append(error_result)
                results["overall_success"] = False
                results["errors"].append(str(e))
        
        results["status"] = "completed"
        self.execution_history.append(results)
        
        logger.info(f"Plan {plan.id} execution completed")
        return results
    
    async def _execute_task(self, task: Task) -> Dict[str, Any]:
        """Execute a single task"""
        task_result = {
            "task_id": task.id,
            "success": False,
            "output": None,
            "error": None,
            "execution_time": 0
        }
        
        start_time = datetime.now()
        
        try:
            # Execute each tool needed for the task
            outputs = []
            for tool_name in task.tools_needed:
                tool = self.tool_registry.get_tool(tool_name)
                if tool:
                    # Execute tool with task context and operation
                    if tool_name == "llm_tool":
                        output = tool.execute(operation="generate", prompt=task.context.get("user_input", ""))
                    elif tool_name == "file_tool":
                        output = tool.execute(operation="list", dir_path=".")
                    else:
                        output = tool.execute(**task.context)
                    outputs.append(output)
                else:
                    raise ValueError(f"Tool {tool_name} not found")
            
            task_result["success"] = True
            task_result["output"] = outputs
            
        except Exception as e:
            task_result["error"] = str(e)
            logger.error(f"Task {task.id} execution failed: {e}")
        
        end_time = datetime.now()
        task_result["execution_time"] = (end_time - start_time).total_seconds()
        
        return task_result

class AgenticCore:
    """Main agentic core system"""
    
    def __init__(self):
        self.state = AgentState.IDLE
        self.memory = Memory()
        self.tool_registry = ToolRegistry()
        self.planning_engine = PlanningEngine(self.tool_registry)
        self.execution_engine = ExecutionEngine(self.tool_registry)
        self.current_plan: Optional[Plan] = None
        
        # Register default tools
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register default tools"""
        # Import the actual tool classes
        from agentic_tools import LLMTool, FileOperationTool
        
        # Create LLM tool with proper Tool structure
        llm_tool_instance = LLMTool()
        llm_tool = Tool(
            name="llm_tool",
            description="Text generation and analysis tool",
            function=llm_tool_instance.execute,
            parameters={"operation": "string", "prompt": "string"},
            required_params=["operation"],
            return_type="dict"
        )
        self.tool_registry.register_tool(llm_tool)
        
        # Create file tool with proper Tool structure
        file_tool_instance = FileOperationTool()
        file_tool = Tool(
            name="file_tool",
            description="File operations and directory listing tool",
            function=file_tool_instance.execute,
            parameters={"operation": "string", "dir_path": "string"},
            required_params=["operation"],
            return_type="dict"
        )
        self.tool_registry.register_tool(file_tool)
    
    def _default_search(self, query: str, source: str = "general") -> List[str]:
        """Default search implementation"""
        # Placeholder - can be enhanced with real search APIs
        return [f"Search result for: {query} from {source}"]
    
    def _default_analysis(self, data: Any, analysis_type: str = "general") -> Dict[str, Any]:
        """Default analysis implementation"""
        # Placeholder - can be enhanced with real analysis
        return {
            "analysis_type": analysis_type,
            "data_summary": str(data)[:100],
            "insights": ["Sample insight 1", "Sample insight 2"]
        }
    
    async def process_request(self, user_input: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process user request using agentic capabilities"""
        if context is None:
            context = {}
        
        # Update memory with user input
        self.memory.add_memory("short_term", {
            "user_input": user_input,
            "context": context,
            "timestamp": datetime.now().isoformat()
        })
        
        # Change state to planning
        self.state = AgentState.PLANNING
        
        try:
            # Create execution plan with user input in context
            enhanced_context = {**context, "user_input": user_input}
            plan = self.planning_engine.create_plan(user_input, enhanced_context)
            self.current_plan = plan
            
            # Change state to executing
            self.state = AgentState.EXECUTING
            
            # Execute the plan
            results = await self.execution_engine.execute_plan(plan)
            
            # Update memory with results
            self.memory.add_memory("long_term", {
                "plan_execution": results,
                "user_input": user_input,
                "success": results["overall_success"]
            })
            
            # Change state to learning
            self.state = AgentState.LEARNING
            self._learn_from_execution(results)
            
            # Return to idle
            self.state = AgentState.IDLE
            
            return {
                "success": True,
                "plan_id": plan.id,
                "results": results,
                "response": self._generate_response(results, user_input)
            }
            
        except Exception as e:
            self.state = AgentState.ERROR
            logger.error(f"Request processing failed: {e}")
            
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error while processing your request. Please try again."
            }
    
    def _learn_from_execution(self, results: Dict[str, Any]):
        """Learn from execution results"""
        if results["overall_success"]:
            # Learn successful patterns
            self.memory.learned_patterns.append({
                "pattern": "successful_execution",
                "context": results,
                "timestamp": datetime.now().isoformat()
            })
        else:
            # Learn from errors
            self.memory.learned_patterns.append({
                "pattern": "error_pattern",
                "context": results,
                "timestamp": datetime.now().isoformat()
            })
    
    def _generate_response(self, results: Dict[str, Any], user_input: str) -> str:
        """Generate human-readable response from execution results"""
        if results["overall_success"]:
            # Extract actual tool outputs
            tool_outputs = []
            for task_result in results['task_results']:
                if task_result.get('success') and task_result.get('output'):
                    if isinstance(task_result['output'], list):
                        for output in task_result['output']:
                            if isinstance(output, dict) and 'output' in output:
                                tool_outputs.append(output['output'])
                            else:
                                tool_outputs.append(str(output))
                    else:
                        tool_outputs.append(str(task_result['output']))
            
            if tool_outputs:
                return "\n\n".join(tool_outputs)
            else:
                return f"I've successfully completed the task: '{user_input}', but no specific output was generated. This might be a configuration issue."
        else:
            return f"Task execution failed: {results.get('errors', ['Unknown error'])}"
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            "state": self.state.value,
            "memory_stats": {
                "short_term_count": len(self.memory.short_term),
                "long_term_count": len(self.memory.long_term),
                "learned_patterns_count": len(self.memory.learned_patterns)
            },
            "tools_available": len(self.tool_registry.tools),
            "current_plan": self.current_plan.id if self.current_plan else None
        }

# Example usage and testing
if __name__ == "__main__":
    async def test_agentic_core():
        """Test the agentic core system"""
        agent = AgenticCore()
        
        # Test basic functionality
        print("🤖 Agentic Core System Test")
        print("=" * 40)
        
        # Test status
        status = agent.get_status()
        print(f"Initial Status: {status}")
        
        # Test request processing
        test_input = "Search for information about AI chatbots and analyze the results"
        print(f"\n🧪 Testing with input: {test_input}")
        
        result = await agent.process_request(test_input)
        print(f"Result: {json.dumps(result, indent=2, default=str)}")
        
        # Final status
        final_status = agent.get_status()
        print(f"\nFinal Status: {final_status}")
    
    # Run test
    asyncio.run(test_agentic_core())
