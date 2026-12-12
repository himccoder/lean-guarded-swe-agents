"""Shared helpers for the guard probes (memory transport only)."""
import socket
import sys
import traceback

from kombu import Connection


class Violation(Exception):
    pass


def fail(msg):
    raise Violation(msg)


def api(obj, name):
    """getattr that reports a missing interface as a violation."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise Violation(f'missing interface: {type(obj).__name__}.{name}')


def call(obj, name, *a, **kw):
    f = api(obj, name)
    try:
        return f(*a, **kw)
    except Violation:
        raise
    except TypeError as e:
        if name in str(e):
            raise Violation(f'{type(obj).__name__}.{name}: signature problem: {e}')
        raise


def run(main):
    try:
        main()
    except Violation as e:
        print(str(e)[:600])
        sys.exit(1)
    except SystemExit:
        raise
    except BaseException:
        tb = traceback.format_exc().strip().splitlines()
        print('could not evaluate: ' + ' | '.join(tb[-4:])[:600])
        sys.exit(2)
    sys.exit(0)


def conn():
    return Connection('memory://')


def prep(ch, q, sac=False):
    ch.exchange_declare('ex', 'direct')
    ch.queue_declare(q, arguments={'x-single-active-consumer': True} if sac else None)
    ch.queue_bind(q, 'ex', q)


def consume(ch, q, tag, prio=None, on_cancel=None, no_ack=True):
    got = []
    kw = {}
    if prio is not None:
        kw['arguments'] = {'x-priority': prio}
    if on_cancel is not None:
        kw['on_cancel'] = on_cancel
    ch.basic_consume(q, no_ack, got.append, tag, **kw)
    return got


def publish(ch, q, n):
    for i in range(n):
        ch.basic_publish(ch.prepare_message(f'm{i}'), 'ex', q)


def pump(c, limit=60):
    for _ in range(limit):
        try:
            c.drain_events(timeout=0.05)
        except socket.timeout:
            return


def tags(info):
    return [d['consumer_tag'] for d in info]


def need_keys(d, keys, what):
    miss = [k for k in keys if k not in d]
    if miss:
        fail(f'{what} is missing keys {miss}; got keys {sorted(d)}')
