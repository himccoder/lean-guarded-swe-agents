from lib import *

def main():
    from kombu import Consumer, Queue, Exchange
    ex = Exchange('ex', 'direct')
    plain = Queue('p', ex, 'p')
    api(plain, 'consumer_priority'); api(plain, 'is_single_active_consumer')
    if plain.consumer_priority != 0 or plain.is_single_active_consumer is not False:
        fail(f"plain Queue: expected consumer_priority 0 and is_single_active_consumer False, got {plain.consumer_priority!r}/{plain.is_single_active_consumer!r}")
    if Queue('p2', ex, consumer_arguments={'x-priority': 6}).consumer_priority != 6:
        fail("Queue(consumer_arguments={'x-priority': 6}).consumer_priority expected 6")
    if Queue('p3', ex, queue_arguments={'x-single-active-consumer': True}).is_single_active_consumer is not True:
        fail("Queue(queue_arguments={'x-single-active-consumer': True}).is_single_active_consumer expected True")
    q1 = call(Queue, 'with_consumer_priority', 'n1', ex, priority=3)
    q1b = call(Queue, 'with_consumer_priority', 'n1b', ex)
    q2 = call(Queue, 'with_single_active_consumer', 'n2', ex, routing_key='rk2')
    q2b = call(Queue, 'with_single_active_consumer', 'n2b', ex, durable=False)
    q3 = call(Queue, 'with_priority_and_sac', 'n3', ex, priority=4, auto_delete=True)
    q3b = call(Queue, 'with_priority_and_sac', 'n3b', ex)
    chk = [
        (q1.consumer_priority, 3, 'with_consumer_priority(priority=3).consumer_priority'),
        (q1.is_single_active_consumer, False, 'with_consumer_priority(...).is_single_active_consumer'),
        (q1b.consumer_priority, 0, 'with_consumer_priority default priority'),
        (q2.is_single_active_consumer, True, 'with_single_active_consumer(...).is_single_active_consumer'),
        (q2.consumer_priority, 0, 'with_single_active_consumer(...).consumer_priority'),
        (q2.durable, True, 'with_single_active_consumer default durable'),
        (q2.routing_key, 'rk2', 'with_single_active_consumer passes **kwargs (routing_key) to Queue'),
        (q2b.durable, False, 'with_single_active_consumer(durable=False).durable'),
        (q3.consumer_priority, 4, 'with_priority_and_sac(priority=4).consumer_priority'),
        (q3.is_single_active_consumer, True, 'with_priority_and_sac(...).is_single_active_consumer'),
        (q3.auto_delete, True, 'with_priority_and_sac passes **kwargs (auto_delete) to Queue'),
        (q3b.consumer_priority, 0, 'with_priority_and_sac default priority'),
        (q3b.durable, True, 'with_priority_and_sac default durable'),
    ]
    for got, want, what in chk:
        if got != want:
            fail(f"{what}: expected {want!r}, got {got!r}")
    for q in (q1, q2, q3):
        if q.name not in ('n1', 'n2', 'n3'):
            fail(f"classmethod-built queue has wrong name {q.name!r}")
    # end to end through Consumer: priority and SAC reach the broker registry
    c = conn(); a = c.channel(); b = c.channel()
    ca = Consumer(a, [Queue.with_priority_and_sac('e', ex, routing_key='e', priority=4)])
    ca.consume()
    cb = Consumer(b, [Queue.with_priority_and_sac('e', ex, routing_key='e', priority=4)])
    cb.consume()
    info = call(a, 'consumer_info', 'e')
    if len(info) != 2 or [d['priority'] for d in info] != [4, 4]:
        fail(f"Consumers on Queue.with_priority_and_sac(priority=4): expected 2 registered consumers with priority 4, got {info}")
    if call(a, 'is_single_active_consumer', 'e') is not True or sum(1 for d in info if d['is_active']) != 1:
        fail("Queue.with_priority_and_sac queue should be a SAC queue with exactly one active consumer")
    cp = Consumer(a, [Queue.with_consumer_priority('f', ex, routing_key='f', priority=7)])
    cp.consume()
    if [d['priority'] for d in call(a, 'consumer_info', 'f')] != [7] or call(a, 'is_single_active_consumer', 'f') is not False:
        fail("Consumer on Queue.with_consumer_priority(priority=7) expected priority 7 on a non-SAC queue")
run(main)
