"""Transport-independent customer service. Offline mode is explicitly not AI."""
import re
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from config import DEMO_OFFLINE
from database.reservations import propose,get_available_tables
from database.marketing import staff_request
from rag.retriever import retrieve

def reply(customer_id,thread_id,text):
    lower=text.lower()
    # Allergy and complaint handling is deterministic for this MVP.
    if any(x in lower for x in ('allerg','peanut','nut-free','gluten-free','celiac','coeliac','cross-contact','anaphyl','intoleran','sesame')):
        staff_request(customer_id,'allergy',text)
        return 'I cannot verify allergy or cross-contact safety. I have recorded a request for staff to check the ingredients with you.'
    if any(x in lower for x in ('complaint','terrible','awful','cold food','bad service','unhappy')):
        staff_request(customer_id,'complaint',text,'We are sorry your experience fell short. Our manager would like to understand what happened and discuss an appropriate next step.')
        return 'I am sorry about your experience. I have recorded your concern for staff review.'
    if not DEMO_OFFLINE:
        from agents.graph import chat
        return chat(customer_id,thread_id,text)
    if any(x in lower for x in ('book','reserve','availability','table')):
        guests=re.search(r'\b([1-8])\s*(?:people|guests|persons|of us)\b',lower)
        date=re.search(r'\b\d{4}-\d{2}-\d{2}\b',lower)
        time=re.search(r'\b\d{2}:\d{2}\b',lower)
        d=date.group() if date else ((datetime.now(ZoneInfo('Asia/Tbilisi'))+timedelta(days=1)).date().isoformat() if 'tomorrow' in lower else None)
        if guests and d and time:
            try:
                if 'availability' in lower: return f'{len(get_available_tables(int(guests.group(1)),d,time.group()))} suitable tables available.'
                return 'Please confirm your booking using the button below.' if propose(customer_id,int(guests.group(1)),d,time.group()) else 'No suitable table available.'
            except ValueError as e: return str(e)
        return 'Offline demo: try “Book a table for 4 guests tomorrow at 19:00”.'
    if any(x in lower for x in ('menu','pizza','cake','price','salad','pasta','cappuccino','lemonade','bruschetta')): return '\n'.join(retrieve(text))
    return 'Welcome to WOSCE Café! Offline demo mode: ask about the menu or book a table for 4 guests tomorrow at 19:00.'

def marketing_copy(instruction):
    if DEMO_OFFLINE: return 'WOSCE Café special: '+instruction.strip()
    from agents.llm import llm
    from langchain_core.messages import SystemMessage,HumanMessage
    return llm.invoke([SystemMessage(content='Draft a short English cafe promotion from the owner instruction. Do not invent discounts, conditions, or dates. Return only draft text.'),HumanMessage(content=instruction)]).content
