from typing import Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from database.reservations import get_available_tables, propose

@tool
def check_availability(party_size:int,date:str,time:str)->str:
    """Check table availability. Date YYYY-MM-DD, time HH:MM in Tbilisi."""
    try: return f'{len(get_available_tables(party_size,date,time))} suitable tables available for {party_size} guests on {date} at {time}.'
    except ValueError as e: return str(e)

@tool
def book_table(party_size:int,date:str,time:str,customer_id:Annotated[int,InjectedState('customer_id')])->str:
    """Propose a reservation for customer approval, not an actual booking. Date YYYY-MM-DD, time HH:MM."""
    try: p=propose(customer_id,party_size,date,time)
    except ValueError as e: return str(e)
    if not p: return 'No suitable table is available.'
    return f'Proposal ready: {party_size} guests on {date} at {time}. Customer must use confirmation button. NOT booked yet.'
