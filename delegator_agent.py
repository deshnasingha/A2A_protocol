from langchain_ollama import ChatOllama
#from db.delegator_schema import userRequest
from langchain_core.prompts import PromptTemplate
import httpx
import json
import asyncio
from typing import Dict, Any


class delegatorAgent:
    def __init__(self, timeout: float = 1000, agent_dict:Dict[str,Dict[str, Any]] = None ):
        self.client = httpx.AsyncClient(timeout = timeout)
        self.agent_dict: Dict[str,Dict[str, Any]] = agent_dict or {}
        # {agent_name: {endpoint: url for agent, capabilities: url for capabiltities}}

        self.prompt = PromptTemplate(input_variables = ["query", "available_agents"],
                            template = ('''You are an intelligent agent selector. Your job is to assign the user request to the most appropriate agent available.

            User request:
            {query}

            Available agents:
            {available_agents}

            Each agent is described by a agent name and a list of capabilities.

            Based on the user request and agent capabilities, select the one agent best suited to handle this request.

            - If multiple agents can handle it, choose the one whose capabilities best match the request.
            - If none of the available agents can handle the request, reply with "No agent found".
            - output should be strictly in json format with the key agent_name and value the chosen agent name taken from Available agents.
              example:
                    if the agent chosen:
                      {{"agent_name" : "the chosen agent name"}}
                                        
                    if no agent chosen:
                      {{"agent_name" : "No agent found"}}
                                        
            Only reply with the agent name of the selected agent, or "No agent found" if no agent is suitable.
            Do not explain your reasoning. Only output the JSON as described above.
            Do not include any additional text, comments,explanations or metadata.'''))


    
    async def get_capabilities(self):
        capabilities= {}
        summaries = []
        for agent, dict in self.agent_dict.items():
            url = dict["capabilities"]
            response = await self.client.get(url)

            #response = json = {
            #agent_name": "math_agent",
            #description": "This agent can solve algebra and arithmetic problems.",
            #"tools": [
            #{
            #"name": "solve_equation",
            #"description": "Solves algebraic equations like 'x^2 + 5x + 6 = 0'.",
            #}, other tools]
            
            response.raise_for_status()
            capability = response.json()
            capabilities[agent] = capability

            agent_name = capability.get("agent_name", agent)
            description = capability.get("description", "No description.")
            tools = capability.get("tools", [])
            tool_names = [tool.get("name", "Unnamed tool") for tool in tools]
            tool_list = ", ".join(tool_names)
            summaries.append(f'{agent_name}:{description} | Tools: {tool_list}')

        string_ = "\n".join(summaries)
        return string_



    async def delegator_agent(self,user_query: str):
         
        available_agents = await self.get_capabilities()
        llm = ChatOllama(model="llama3")

        llmChain = self.prompt | llm

        response =  llmChain.invoke({"query": user_query,"available_agents":available_agents})
        content = response.content
        response_= json.loads(content)

        agent_name = response_.get("agent_name")
        if agent_name == "No agent found":
            return {"error": "No suitable agent to handle the request."}
        
        if agent_name not in self.agent_dict:
            raise ValueError("Invalid agent selected by LLM")
        
        
        request_url = self.agent_dict[agent_name]["endpoint"]
        payload = {"query": user_query}
        response_final = await self.client.post(request_url,json = payload)

        return response_final.json()



print()

agent_dict = {"email_agent": {"endpoint":"http://127.0.0.1:8000/respond", "capabilities": "http://127.0.0.1:8000/agent_card"}}
agent = delegatorAgent( agent_dict=agent_dict)
capabilities = asyncio.run(agent.delegator_agent("send an email to example@gmail.com, saying hello!"))
print(capabilities)

