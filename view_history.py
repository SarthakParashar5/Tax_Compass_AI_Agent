## Ye file production me nahi use hogi
## Just for checking history of user

import asyncio
import sys
sys.stdout.reconfigure(encoding='utf-8')
from app.config import REDIS_URL
from langgraph.checkpoint.redis import AsyncRedisSaver

async def view_history(thread_id: str):
    print(f"\nFetching chat history for: {thread_id}\n" + "-"*50)
    
    saver = AsyncRedisSaver(redis_url=REDIS_URL)
    
    config = {"configurable": {"thread_id": thread_id}}
    checkpoint_tuple = await saver.aget_tuple(config)
    
    if not checkpoint_tuple:
        print("Error: No history found for this Thread ID.")
        return

    # Extract messages from the checkpoint state
    state = checkpoint_tuple.checkpoint.get("channel_values", {})
    messages = state.get("messages", [])
    
    if not messages:
        print("Chat history is empty.")
        return

    for msg in messages:
        # Check if it's a tuple (like ("user", "hello")) or an object (like HumanMessage)
        if isinstance(msg, tuple):
            role, content = msg
        else:
            role = msg.type
            content = msg.content
            
        role_label = "User" if role in ["human", "user"] else "AI"
        print(f"{role_label}: {content}\n")

if __name__ == "__main__":
    # Aap yahan apni thread ID daal sakte hain
    THREAD_ID = "thread_33d320acf137"
    asyncio.run(view_history(THREAD_ID))
