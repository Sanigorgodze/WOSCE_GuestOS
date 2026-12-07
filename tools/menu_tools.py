from typing import Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from rag.chroma_retriver import retrieve
from database.marketing import staff_request

@tool
def search_menu(query:str)->str:
    """Retrieve fictional cafe menu prices and ingredients. Never guarantee allergen safety."""
    return '\n'.join(retrieve(query))

@tool
def notify_staff(question:str,customer_id:Annotated[int,InjectedState('customer_id')])->str:
    """Escalate an uncertain menu question, allergy concern or complaint to cafe staff."""
    staff_request(customer_id,'customer question',question)
    return 'Staff request recorded. No staff response has been received yet.'
