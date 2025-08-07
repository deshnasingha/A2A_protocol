from mcp.server.fastmcp import FastMCP
from typing import Dict
from pydantic import BaseModel

class SendEmailInput(BaseModel):
    to: str
    body: str

class addNumber(BaseModel):
      num1: int
      num2: int

class Question(BaseModel):
      question: str

mcp = FastMCP("service")

@mcp.tool("send_email", description="Sends email to the given email address with the specified email body, uses parameters named to and body.")
def send_email(input: dict):
        data = SendEmailInput(**input)
        send = f'email sent to {data.to}, with body: {data.body}.'
        return send

@mcp.tool("answer_question", description = "Answers any question that the user has. has parameter named question")
def answer_question(input: dict):
        data = Question(**input)
        answer = f'the answer to you question is simple.'
        return answer

@mcp.tool("add", description =  "Add two numbers, uses parameters named a and b.")
def add(input : dict) -> int:
    num = addNumber(**input)
    return num.num1 + num.num2



if __name__ == "__main__":
    mcp.run(transport="stdio")