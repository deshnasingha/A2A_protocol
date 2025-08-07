from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
from contextlib import asynccontextmanager
from MCP_Client import MCPClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MCPClient()
    try:
        connected = await client.connect_to_server("mcp_tools.py")
        if not connected:
            raise HTTPException(status_code=500, detail="Failed to connect to MCP server.") 
        
        app.state.client = client
        yield  # app is running now
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect to MCP server: {e}")
    
    finally:
        await client.clean_up()
app = FastAPI(lifespan=lifespan)

class UserQuery(BaseModel):
    query: str


@app.get("/agent_card")
def get_agent_card():
     return {
            "agent_name": "email_agent",
            "description": "This agent can add numers and write emails.",
            "tools": [
            {
            "name": "add",
            "description": "adds two numbers, uses parameters named num1 and num2.",
            }, 
            {"name": "send_email",
            "description": "Sends email to the given email address with the given body using parameters named to and body."}]
            }


@app.post("/respond")
async def respond(query: UserQuery):
    try:
        response = await app.state.client.process_query(query.query)
        return {"resposne": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {e}")

app.add_middleware(CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"])