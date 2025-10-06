import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from tools.utils.notion_endpoints import get_from_notion
from time import sleep

def listen_notion_email_update(name: str):
    while True:
        record = get_from_notion(filter_property="Name", filter_value=name, filter_type="equals")
        print(record)
        if record[0]['contact_available']:
            print("Human input detected:", record[0]['email'])
            return record[0]['email']
        print("Waiting for human input...")
        sleep(10)