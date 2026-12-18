import json, queue
from flask import Blueprint, Response, session
from .common import login_required
from ..services.event_bus import subscribe, unsubscribe
events_bp=Blueprint("events",__name__)

@events_bp.get("/events")
@login_required
def events():
    q=subscribe()
    def generate():
        try:
            yield "event: ready\ndata: {}\n\n"
            while True:
                try: item=q.get(timeout=20); yield f"data: {json.dumps(item,ensure_ascii=False)}\n\n"
                except queue.Empty: yield ": keepalive\n\n"
        finally: unsubscribe(q)
    return Response(generate(),mimetype="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
