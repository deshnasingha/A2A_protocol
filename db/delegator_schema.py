from pydantic import BaseModel


class userRequest(BaseModel):
    text = str