from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q'); prep(a, 'qs', sac=True); prep(a, 'qs2', sac=True); prep(a, 'qd'); prep(a, 'qds', sac=True)
    # 1. basic_cancel calls on_cancel(tag) once
    calls = []
    consume(a, 'q', 'T1', on_cancel=calls.append)
    a.basic_cancel('T1')
    if calls != ['T1']:
        fail(f"basic_cancel('T1') for a consumer registered with on_cancel: expected on_cancel called once with 'T1', got {calls}")
    # 2. exceptions do not propagate, cancellation still completes and promotes
    def boom(tag):
        raise RuntimeError('boom')
    consume(a, 'qs', 'EA', on_cancel=boom); consume(b, 'qs', 'EB')
    try:
        a.basic_cancel('EA')
    except Exception as e:
        fail(f"an exception raised by on_cancel propagated out of basic_cancel: {type(e).__name__}: {e}")
    if call(a, 'get_active_consumer', 'qs') != 'EB':
        fail(f"after cancelling active EA (its on_cancel raised), expected standby EB promoted, got active {call(a, 'get_active_consumer', 'qs')!r}")
    # 3. close notifies every consumer of the channel and promotes
    f = {'P': [], 'X': [], 'Y': []}
    consume(a, 'qs2', 'P', on_cancel=f['P'].append); consume(b, 'qs2', 'Q')
    consume(a, 'q', 'X', on_cancel=f['X'].append); consume(a, 'qd', 'Y', on_cancel=f['Y'].append)
    a.close()
    for t in 'PXY':
        if f[t] != [t]:
            fail(f"Channel.close() should call on_cancel for each of its consumers; consumer {t!r} got calls {f[t]}")
    if call(b, 'get_active_consumer', 'qs2') != 'Q':
        fail(f"after close() of the channel holding active consumer P, expected standby Q promoted, got {call(b, 'get_active_consumer', 'qs2')!r}")
    # 4. queue_delete notifies every consumer of the queue (both channels), SAC and non-SAC
    c2 = conn(); d1 = c2.channel(); d2 = c2.channel()
    prep(d1, 'nd'); prep(d1, 'sd', sac=True)
    h = {'N1': [], 'N2': [], 'S1': [], 'S2': []}
    consume(d1, 'nd', 'N1', on_cancel=h['N1'].append); consume(d2, 'nd', 'N2', on_cancel=h['N2'].append)
    consume(d1, 'sd', 'S1', on_cancel=h['S1'].append); consume(d2, 'sd', 'S2', on_cancel=h['S2'].append)
    d1.queue_delete('nd'); d1.queue_delete('sd')
    for t in h:
        if h[t] != [t]:
            fail(f"Channel.queue_delete should call on_cancel for every consumer of the queue; consumer {t!r} got calls {h[t]}")
run(main)
