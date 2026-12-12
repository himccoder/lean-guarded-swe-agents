from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q', sac=True); prep(a, 'n')
    consume(a, 'q', 'A', prio=5); consume(b, 'q', 'B', prio=1); consume(a, 'q', 'C', prio=3)
    consume(a, 'n', 'N1')
    if call(a, 'is_single_active_consumer', 'q') is not True or call(a, 'is_single_active_consumer', 'n') is not False:
        fail("is_single_active_consumer expected True for the SAC queue and False for a plain queue")
    if call(a, 'get_active_consumer', 'q') != 'A':
        fail(f"get_active_consumer('q') expected 'A', got {call(a, 'get_active_consumer', 'q')!r}")
    if sorted(call(a, 'get_standby_consumers', 'q')) != ['B', 'C']:
        fail(f"get_standby_consumers('q') expected tags B and C, got {call(a, 'get_standby_consumers', 'q')!r}")
    st = call(a, 'get_sac_status', 'q')
    if not isinstance(st, dict):
        fail(f"get_sac_status('q') expected a dict, got {st!r}")
    need_keys(st, ['queue', 'active', 'standby', 'consumer_count'], 'get_sac_status result')
    if st['queue'] != 'q' or st['active'] != 'A' or sorted(st['standby']) != ['B', 'C']:
        fail(f"get_sac_status('q') expected queue='q', active='A', standby=[B,C]; got {st}")
    if call(a, 'get_sac_status', 'n') is not None:
        fail(f"get_sac_status on a non-SAC queue expected None, got {call(a, 'get_sac_status', 'n')!r}")
    info = call(a, 'consumer_info', 'q')
    act = {d['consumer_tag']: d['is_active'] for d in info}
    if act != {'A': True, 'B': False, 'C': False}:
        fail(f"consumer_info('q') is_active flags on SAC queue expected only A active, got {act}")
    if tags(info) != ['A', 'C', 'B']:
        fail(f"consumer_info('q') expected order by priority ['A','C','B'], got {tags(info)}")
run(main)
