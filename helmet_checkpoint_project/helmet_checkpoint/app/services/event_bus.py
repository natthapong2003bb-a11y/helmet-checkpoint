import queue, threading, json
_subscribers = set()
_lock = threading.Lock()

def publish(event):
    with _lock:
        for q in list(_subscribers):
            try: q.put_nowait(event)
            except queue.Full: _subscribers.discard(q)

def subscribe():
    q = queue.Queue(maxsize=100)
    with _lock: _subscribers.add(q)
    return q

def unsubscribe(q):
    with _lock: _subscribers.discard(q)
