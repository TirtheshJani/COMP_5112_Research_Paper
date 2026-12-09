"""Reachy Jigsaw as a Reachy Mini app: the same session the laptop launcher runs (docs/jigsaw/DEPLOY_ROBOT.md)."""
import threading

from reachy_mini import ReachyMini, ReachyMiniApp

from jigsaw.launch import pick_mode
from jigsaw.session import open_session, run_session


class ReachyJigsaw(ReachyMiniApp):
    custom_app_url: str | None = "http://0.0.0.0:8042"   # our Flask viewer; read by the daemon with a regex
    dont_start_webserver: bool = True                    # so the SDK does not start a second server on 8042

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        # client.get_status().model_dump() ran against the simulated daemon (reachy-mini 1.15.0, scripts/check_app_sim.py,
        # results/probes/check_app_sim.txt). UNVERIFIED on the robot, which runs reachy-mini 1.15.1: P4 starts it there.
        status = reachy_mini.client.get_status().model_dump()
        session = open_session(pick_mode(status), mini=reachy_mini, viewer_host="0.0.0.0", viewer_port=8042, voice_in=False)
        try:
            run_session(session, stop=stop_event)
        finally:
            session.close()


if __name__ == "__main__":
    app = ReachyJigsaw()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
