from lib import *

def main():
    from kombu import Consumer, Queue, Exchange
    c = conn(); a = c.channel(); b = c.channel()
    ex = Exchange('ex', 'direct')
    sacq = lambda: Queue('q', ex, 'q', queue_arguments={'x-single-active-consumer': True})
    plain = Queue('plain', ex, 'plain')
    seen1, seen2 = [], []
    try:
        c1 = Consumer(a, [sacq()], on_cancel=seen1.append)
    except TypeError as e:
        fail(f"Consumer(..., on_cancel=callback) not accepted: {e}")
    c2 = Consumer(b, [sacq()])
    c3 = Consumer(a, [plain]); c4 = Consumer(b, [plain])
    if len(api(c1, 'cancel_notify_callbacks')) != 1:
        fail("Consumer(on_cancel=cb) expected cancel_notify_callbacks to contain exactly cb")
    if list(c2.cancel_notify_callbacks) != [] or c2.cancel_notify_callbacks is c4.cancel_notify_callbacks:
        fail("Consumer without on_cancel: cancel_notify_callbacks should default to its own empty list")
    if call(c1, 'on_cancel_notify', seen2.append) is not c1 or len(c1.cancel_notify_callbacks) != 2:
        fail("Consumer.on_cancel_notify(cb) should append cb and return the consumer itself")
    c1.consume(); c2.consume(); c3.consume(); c4.consume()
    t1 = call(a, 'get_active_consumer', 'q')
    if call(c1, 'is_active_on', 'q') is not True or call(c2, 'is_active_on', 'q') is not False:
        fail("SAC queue 'q': c1 consumed first, c2 second; expected is_active_on('q') True for c1 and False for c2")
    if call(c1, 'consuming_from_sac', 'q') is not True or call(c2, 'consuming_from_sac', 'q') is not True or call(c3, 'consuming_from_sac', 'plain') is not False:
        fail("consuming_from_sac expected True for consumers of the SAC queue 'q' (active or standby) and False for a plain queue")
    if list(api(c1, 'active_consumer_tags')) != [t1] or list(api(c2, 'active_consumer_tags')) != []:
        fail(f"active_consumer_tags expected [{t1!r}] for the active consumer c1 and [] for standby c2; got {list(c1.active_consumer_tags)} / {list(c2.active_consumer_tags)}")
    c1.cancel()
    if seen1 != [t1] or seen2 != [t1]:
        fail(f"cancelling a Consumer should invoke every cancel_notify_callbacks entry with the consumer tag {t1!r}; got {seen1} and {seen2}")
    if call(c2, 'is_active_on', 'q') is not True:
        fail("after c1.cancel(), standby consumer c2 should be active on 'q'")
run(main)
