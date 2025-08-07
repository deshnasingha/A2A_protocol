from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from mcp import ClientSession
from mcp import StdioServerParameters
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_ollama import ChatOllama
from langchain.chains import LLMChain
import json
import sys
import asyncio
from mcp.client.stdio import stdio_client
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# Globals for tools, prompt, llm_chain
tools = []
tool_descriptions = ""
tool_names = ""
llm_chain1 = None
client_session = None

# @app.on_event("startup")
# async def startup_event():
#     global tools, tool_descriptions, tool_names, llm_chain1, client_session
   
#     server_params = StdioServerParameters(
#         command="python",
#         args=["server/mcp_tools.py"],
#         env=None,  # Optional
#     )
    
#     client_session= await stdio_client(server_params).__aenter__()
#     read, write = client_session
#     session = ClientSession(read, write)
#     await session.initialize()
            
#     tools = await load_mcp_tools(session)
#     tool_descriptions = "\n".join([f"{t.name}: {t.description}" for t in tools])
#     tool_names = ", ".join([t.name for t in tools])

            
#     llm = ChatOllama(model="llama3")

      
#     prompt1=PromptTemplate(
#              input_variables=["input", "agent_scratchpad", "tools", "tool_names"],

#              template=("""You are an intelligent agent with access to the following tools:

#                         {tools}
#                        Answer the question by reasoning step-by-step. At the end, decide which action to take and the exact JSON-formatted input for that action.

#                         Use this format exactly:
#                         {{
#                         "Question": "the input question you must answer",
#                         "Thought": "your reasoning about what to do next",
#                         "Action": "the action to take (choose one from [{tool_names}]"),
#                         "Action Input": {{"param1": "value1", 
#                                           "param2": "value2"}},
#                         }}
#                         IMPORTANT:
#                         - Only output valid JSON (starting with `{{` and ending with `}}`.
#                         - Do not include explanations, comments, or extra text outside the JSON.
#                         - Only use the provided tool names.

#                         Begin!

#                         Question: {input}
#                         Thought: {agent_scratchpad}"""))
            
            
#     llm_chain1 = LLMChain(llm=llm, prompt=prompt1)


class UserQuery(BaseModel):
    query: str


@app.post("/respond")
async def respond(query: UserQuery):
    global tools, tool_descriptions, tool_names, llm_chain1, client_session
                   
    server_params = StdioServerParameters(
        command="python",
        args=["server/mcp_tools.py"],
        env=None,  # Optional
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            tools = await load_mcp_tools(session)
            print("Available tools:", [tool.name for tool in tools])
            tool_descriptions = "\n".join([f"{t.name}: {t.description}" for t in tools])
            tool_names = ", ".join([t.name for t in tools])

            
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
                        "Action": "the action to take (choose one from [{tool_names}]"),
                        "Action Input": {{"param1": "value1", 
                                          "param2": "value2"}},
                        }}
                       
                        Use this format exactly if the tool requires 1 parameter:
                        {{
                        "Question": "the input question you must answer",
                        "Thought": "your reasoning about what to do next",
                        "Action": "the action to take (choose one from [{tool_names}]"),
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
                    
            response1 = llm_chain1.invoke({"input": query.query,"tools": tool_descriptions,"tool_names": tool_names,"agent_scratchpad": ""})
                        
            parse = json.loads(response1["text"])
            tool_name = parse["Action"]
            tool_input = parse["Action Input"]
                        
            try:
                    tool = next((t for t in tools if t.name == tool_name ),None)
                    if tool is None:
                        return {"error": f"Tool '{tool_name}' not found."}
                    response2 = await tool.ainvoke({"input":tool_input})
                    
                    return {"response": response2}
            except Exception as e:
                    return {"error": f"Error invoking tool '{tool_name}': {str(e)}"}    
        except Exception as e:
                return {f"An error {e} occurred:"}



@app.get("/agent_card")
def get_agent_card():
     return {
            "agent_name": "math and email_agent",
            "description": "This agent can add numers and write emails.",
            "tools": [
            {
            "name": "add",
            "description": "adds two numbers, uses parameters named num1 and num2.",
            }, 
            {"name": "send_email",
            "description": "Sends email to the given email address with the given body using parameters named to and body."}]
            }
                               
   