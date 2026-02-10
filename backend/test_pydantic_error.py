from pydantic import BaseModel
from typing import List, Optional

class Author(BaseModel):
    name: str

try:
    print("Testing Author(name='test', id=None)...")
    a = Author(name="test", id=None, affiliation=None)
    print("Success:", a)
except Exception as e:
    print("Failed:", e)
