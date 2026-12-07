
#This script maintains conversation messages
from langgraph.graph import MessagesState
class AgentState(MessagesState):
    customer_id: int
