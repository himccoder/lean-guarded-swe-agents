from lib import *

def main():
    try:
        import kombu, kombu.transport.virtual, kombu.transport.memory  # noqa
    except Exception as e:
        fail(f'import error in working tree: {type(e).__name__}: {e}')
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q', sac=True)
    got_a = consume(a, 'q', 'A', prio=0)
    got_b = consume(b, 'q', 'B', prio=0, on_cancel=lambda t: None)
    if call(a, 'is_single_active_consumer', 'q') is not True:
        fail("Channel.is_single_active_consumer('q') should be True after declaring with x-single-active-consumer")
    act = call(a, 'get_active_consumer', 'q')
    if act != 'A':
        fail(f"get_active_consumer('q') expected 'A' (first registered), got {act!r}")
    info = call(a, 'consumer_info', 'q')
    if not isinstance(info, list) or len(info) != 2:
        fail(f"consumer_info('q') expected a list of 2 dicts, got {info!r}")
    publish(a, 'q', 1); pump(c)
    if (len(got_a), len(got_b)) != (1, 0):
        fail(f'one message published to SAC queue with consumers A (active) and B (standby): expected A=1,B=0, got A={len(got_a)},B={len(got_b)}')
    from kombu import Consumer, Queue, Exchange
    for n in ('with_consumer_priority', 'with_single_active_consumer', 'with_priority_and_sac'):
        api(Queue, n)
    for n in ('is_single_active_consumer', 'consumer_priority'):
        api(Queue('x', Exchange('ex')), n)
    try:
        Consumer(a, [], on_cancel=lambda t: None)
    except TypeError as e:
        fail(f'Consumer(on_cancel=...) not accepted: {e}')
    for n in ('promote_consumer', 'get_consumer_count', 'consumer_events', 'clear_consumer_events', 'list_consumers',
              'get_sac_status', 'get_standby_consumers', 'get_consumer_priority', 'consumer_priority_map',
              'consumer_registry_snapshot', 'consumer_tags'):
        api(a, n)
run(main)
