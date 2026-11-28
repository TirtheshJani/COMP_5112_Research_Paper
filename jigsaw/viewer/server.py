"""Flask server for the projector view.

GET  /            the built UI (jigsaw/viewer/static, committed, so the demo needs no Node)
GET  /events      server-sent events, one JSON event per message (CONTRACTS section 5)
GET  /frame.jpg   latest camera JPEG, never cached (204 before the first frame)
GET  /picture.png the picture printed on the fronts, sliced by the board panel
POST /reset       with a command queue: pushes "reset", and the app clears its own board and publishes the
                  empty board. Without one: publishes an empty board event and leaves the app's board (S6).
                  JSON body only, so a cross-site form post cannot trigger it.
POST /command     {"command": "ask" | "again" | "next" | "reset"} into the command queue (P1 S15). "stop" is
                  refused: a stray click must not end a demo. JSON body only, 404 without a queue.
GET  /audio/<id>.wav  a clip of BrowserAudio from the AudioStore (P1 S12)
GET  /back.png    the printed back grid, one pixel per cell, white for 1

serve(bus) runs this in a daemon thread. If the port is taken it logs a warning and returns None, so
the app loop carries on without a viewer. The port is probed with a plain bind first: werkzeug sets
SO_REUSEADDR, which on Windows would let a second viewer bind a port that is already serving.
"""
import json
import logging
import socket
import threading
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, Response, abort, request, send_file
from werkzeug.serving import BaseWSGIServer, make_server

from jigsaw.patch import back_grid
from jigsaw.viewer.audio import AudioStore
from jigsaw.viewer.commands import CommandQueue
from jigsaw.viewer.events import EventBus

log = logging.getLogger(__name__)

STATIC = Path(__file__).parent / "static"
PICTURE = Path(__file__).resolve().parents[2] / "print" / "picture_portrait.png"
HEARTBEAT_S = 15.0
COMMANDS = {"ask", "again", "next", "reset"}


def create_app(bus: EventBus, static_dir: Path = STATIC, picture: Path | None = PICTURE,
               heartbeat: float = HEARTBEAT_S, commands: CommandQueue | None = None,
               audio: AudioStore | None = None) -> Flask:
    static_dir = Path(static_dir)
    app = Flask(__name__, static_folder=str(static_dir), static_url_path="")

    @app.get("/")
    def index():
        page = static_dir / "index.html"
        if not page.is_file():
            return "Viewer UI is not built. Run: cd viewer-ui && npm run build", 503
        return send_file(page)

    @app.get("/events")
    def events():
        def stream():
            sub = bus.subscribe(heartbeat=heartbeat)
            try:
                yield "retry: 1000\n\n"
                for event in sub:
                    yield ": ping\n\n" if event is None else f"data: {json.dumps(event)}\n\n"
            finally:
                sub.close()

        return Response(stream(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    @app.get("/frame.jpg")
    def frame():
        jpeg = bus.latest_frame()
        if jpeg is None:
            return "", 204
        return Response(jpeg, mimetype="image/jpeg", headers={"Cache-Control": "no-store, max-age=0"})

    @app.get("/picture.png")
    def picture_png():
        if picture is None or not Path(picture).is_file():
            abort(404)
        return send_file(picture)

    @app.post("/reset")
    def reset():
        if not request.is_json:
            return "POST /reset needs a JSON body", 415
        if commands is not None:
            commands.push("reset")
        else:
            bus.publish({"type": "board", "placed": []})
        return "", 204

    @app.post("/command")
    def command():
        if commands is None:
            abort(404)
        if not request.is_json:
            return "POST /command needs a JSON body", 415
        body = request.get_json(silent=True)
        word = body.get("command") if isinstance(body, dict) else None
        if word not in COMMANDS:
            return f"command must be one of {sorted(COMMANDS)}", 400
        commands.push(word)
        return "", 204

    @app.get("/audio/<int:clip_id>.wav")
    def audio_wav(clip_id: int):
        wav = audio.get(clip_id) if audio is not None else None
        if wav is None:
            abort(404)
        return Response(wav, mimetype="audio/wav", headers={"Cache-Control": "no-store"})

    @app.get("/back.png")
    def back_png():
        ok, png = cv2.imencode(".png", (back_grid() == 1).astype(np.uint8) * 255)
        if not ok:
            abort(500)
        return Response(png.tobytes(), mimetype="image/png")

    return app


def serve(bus: EventBus, port: int = 8765, host: str = "127.0.0.1", picture: Path | None = PICTURE,
          commands: CommandQueue | None = None, audio: AudioStore | None = None) -> BaseWSGIServer | None:
    """Start the viewer in a daemon thread and return its server (call .shutdown() to stop), or None."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind((host, port))
        server = make_server(host, port, create_app(bus, picture=picture, commands=commands, audio=audio),
                             threaded=True)
    except (OSError, SystemExit) as e:           # werkzeug prints the bind error and calls sys.exit(1)
        log.warning("viewer not started: port %d unavailable (%r)", port, e)
        return None
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, name="viewer", daemon=True).start()
    log.info("viewer at http://%s:%d/ (board picture: %s)", host, port, picture)
    return server
