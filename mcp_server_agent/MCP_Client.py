from mcp.client.stdio import stdio_client
import os
import json
from typing import Optional
from contextlib import AsyncExitStack
from mcp import ClientSession, StdioServerParameters
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
import traceback
from langchain.chains import LLMChain
from langchain_mcp_adapters.tools import load_mcp_tools

class MCPClient:
    def __init__(self):
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.llm = ChatOllama(model="llama3")
        self.tools =[]   
        self.tool_names = ""
        self.tool_descriptions = ""   


    async def connect_to_server(self, server_path: str):
        try:

            is_python = server_path.endswith(".py")
            if not is_python:
                raise ValueError("Server path must point to a Python file.")
            
            server_params = StdioServerParameters(
            command = "python", args =[server_path], env = None
            )
            stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))

            self.stdio , self.write = stdio_transport
            self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))
            await self.session.initialize()

            self.tools = await load_mcp_tools(self.session)
            print("Available tools:", [tool.name for tool in self.tools])
            self.tool_descriptions = "\n".join([f"{t.name}: {t.description}" for t in self.tools])
            self.tool_names = ", ".join([t.name for t in self.tools])
            
            return True
        except Exception as e:
            return {f"Failed to connect to server: {e}"}
            


    async def process_query(self, query: str):
        try:
            llm = ChatOllama(model="llama3")
            
            prompt1=PromptTemplate(
             input_variables=["input", "agent_scratchpad", "tools", "tool_names"],

             template=("""You are an intelligent agent with access to the following tools:

                        {tools}
                       Answer the question by reasoning step-by-step. At the end, decide which action to take and the exact JSON-formatted input for that action.

                        Use this format exactly if the tool requires 2 parameters:
                        {{
                        "Question": "the input question you must answer",
                        "Thought": "your reasoning about what to do next",
                        "Action": "the action to take (choose one from {tool_names}"),
                        "Action Input": {{"param1": "value1", 
                                          "param2": "value2"}},
                        }}
                       
                        Use this format exactly if the tool requires 1 parameter:
                        {{
                        "Question": "the input question you must answer",
                        "Thought": "your reasoning about what to do next",
                        "Action": "the action to take (choose one from {tool_names}"),
                        "Action Input": {{"question": "value1"}},
                        }}
                       
                        IMPORTANT:
                        - Only output valid JSON (starting with `{{` and ending with `}}`.
                        - Do not include explanations, comments, or extra text outside the JSON.
                        - Only use the provided tool names.
                        - The Action Input must **always** include all required parameter names and their values as key-value pairs, even if there is only one.
                        - Never leave Action Input empty.

                        Begin!

                        Question: {input}
                        Thought: {agent_scratchpad}"""))
            
            llm_chain1 = LLMChain(llm=llm, prompt=prompt1)            
            try:
                    
               response1 = llm_chain1.invoke({"input": query,"tools": self.tool_descriptions,"tool_names": self.tool_names,"agent_scratchpad": ""})
                        
               parse = json.loads(response1["text"])
               tool_name =  parse["Action"].lower()
               tool_input = parse["Action Input"]
                        
               try:
                         tool = next((t for t in self.tools if t.name == tool_name ),None)
                         if tool is None:
                              return {"error": f"Tool '{tool_name}' not found., {self.tool_names}"}
                         response2 = await tool.ainvoke({"input":tool_input})
                    
                         return response2
               except Exception as e:
                         tb_str = traceback.format_exc()
                         return {"error": f"Error invoking tool '{tool_name}': {e}", "traceback": tb_str}    
            except Exception as e:
                    return {f"An error {e} occurred:"}
            
        except Exception as e:
            return {f"Failed to process query: {e}"}
        


    async def clean_up(self):
        try:
            await self.exit_stack.aclose()

        except Exception as e:
            return {f"Failed to clean up resources: {e}"}
        
            