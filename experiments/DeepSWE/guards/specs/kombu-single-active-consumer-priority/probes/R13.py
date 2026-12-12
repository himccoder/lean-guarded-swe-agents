import os
from lib import *
from kombu import Connection

def scenario(make, label):
    c1 = make(); a = c1.channel()
    prep(a, 'q', sac=True)
    consume(a, 'q', 'A'); consume(a, 'q', 'B')
    if call(a, 'get_consumer_count', 'q') != 2:
        raise Exception(f'precondition failed on {label}: consumer count not 2')
    c2 = make(); b = c2.channel()
    n = call(b, 'get_consumer_count', 'q')
    info = call(b, 'consumer_info')
    snap = call(b, 'consumer_registry_snapshot')
    if n != 0 or info != [] or snap.get('q'):
        fail(f"{label} transport has class-level global_state: creating a new Connection/Transport must clear consumer state; "
             f"expected get_consumer_count('q')==0, consumer_info()==[], empty snapshot; got {n}, {info}, {snap}")
    # new registrations on the fresh transport work normally
    prep(b, 'q', sac=True)
    consume(b, 'q', 'A'); consume(b, 'q', 'B')
    if call(b, 'get_consumer_count', 'q') != 2 or call(b, 'get_active_consumer', 'q') != 'A':
        fail(f"{label}: after reuse of tags on a fresh transport, expected 2 consumers and active 'A'")

def main():
    scenario(lambda: Connection('memory://'), 'memory')
    d = os.path.join(os.environ.get('GUARD_TMP', '/tmp'), 'fsq')
    os.makedirs(d, exist_ok=True)
    scenario(lambda: Connection('filesystem://', transport_options={'data_folder_in': d, 'data_folder_out': d}), 'filesystem')
run(main)
