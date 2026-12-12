import sys, time, uuid, traceback
from kombu import Connection


class Violation(Exception):
    pass


class NoInfo(Exception):
    pass


def run(main):
    try:
        main()
    except Violation as e:
        print(str(e)[:700])
        sys.exit(1)
    except NoInfo as e:
        print('no information: %s' % e)
        sys.exit(2)
    except SystemExit:
        raise
    except BaseException as e:  # error inside code under test
        tb = traceback.extract_tb(e.__traceback__)
        where = '%s:%s' % (tb[-1].filename.split('/')[-1], tb[-1].lineno) if tb else ''
        print('unexpected %s: %s (at %s)' % (type(e).__name__, str(e)[:300], where))
        sys.exit(1)
    sys.exit(0)


def need(cond, msg):
    if not cond:
        raise Violation(msg)


def uniq(p):
    return '%s-%s' % (p, uuid.uuid4().hex[:8])


def channel(**topts):
    c = Connection(transport='memory', transport_options=topts or None)
    return c, c.channel()


def topo(ch, queue, args=None, ex=None, rk=None, ex_type='direct'):
    """Declare exchange `ex` (if given), queue with raw x-* arguments, and bind."""
    if ex:
        ch.exchange_declare(ex, ex_type)
    ch.queue_declare(queue=queue, arguments=dict(args or {}))
    if ex:
        ch.queue_bind(queue, ex, rk if rk is not None else queue)


def publish(ch, ex, rk, body, headers=None, properties=None):
    msg = ch.prepare_message(body, headers=dict(headers or {}),
                             properties=dict(properties or {}))
    ch.basic_publish(msg, ex, rk)
    return msg


def text(b):
    return b.decode() if isinstance(b, (bytes, bytearray)) else str(b)


def get(ch, q, no_ack=True):
    return ch.basic_get(q, no_ack=no_ack)


def drain_bodies(ch, q, limit=50):
    out = []
    for _ in range(limit):
        m = ch.basic_get(q, no_ack=True)
        if m is None:
            break
        out.append(text(m.body))
    return out


def remaining(ch, m):
    """message_ttl_remaining accepting either a Message or the raw dict."""
    try:
        return ch.message_ttl_remaining(m)
    except (TypeError, KeyError, AttributeError):
        if isinstance(m, dict):
            return ch.message_ttl_remaining(ch.Message(m, channel=ch))
        return ch.message_ttl_remaining({'properties': m.properties,
                                         'headers': m.headers})


def val(x):
    return x() if callable(x) else x


def sleep_past(ms):
    time.sleep(ms / 1000.0 + 0.35)


def death(m):
    d = (m.headers or {}).get('x-death')
    return d if isinstance(d, list) else []


def call_dead_letter(ch, m, queue, reason):
    try:
        return ch.dead_letter(m, queue, reason)
    except (TypeError, KeyError, AttributeError):
        raw = getattr(m, '_raw', None)
        if raw is None:
            raise
        return ch.dead_letter(raw, queue, reason)


def chain(ch, names, ex0=None):
    """q0 -> q1 -> ... through dead-lettering (queue i dead-letters to exchange dx-i, bound by q(i+1))."""
    for i, n in enumerate(names):
        args = {}
        if i + 1 < len(names):
            args['x-dead-letter-exchange'] = 'dx-' + n
        topo(ch, n, args)
    for i, n in enumerate(names[:-1]):
        ch.exchange_declare('dx-' + n, 'direct')
        ch.queue_bind(names[i + 1], 'dx-' + n, 'k')
    ch.exchange_declare(ex0, 'direct')
    ch.queue_bind(names[0], ex0, 'k')
