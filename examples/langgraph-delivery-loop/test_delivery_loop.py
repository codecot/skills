"""Tests for the delivery loop. Skipped when langgraph is not installed."""
import unittest

try:
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.types import Command

    import delivery_loop as dl
    HAVE_LANGGRAPH = True
except ImportError:  # pragma: no cover
    HAVE_LANGGRAPH = False


def drive(app, cfg, person="merge"):
    """Answer every wait: a fake runner event, or the person's answer."""
    waits, n = [], 0
    while (wait := dl.waiting_for(app, cfg)) is not None:
        waits.append(wait)
        if wait["waiting_for"] == "runner":
            n += 1
            answer = {"commit": f"c{n:06d}"}
        else:
            answer = person
        app.invoke(Command(resume=answer), cfg)
    return waits


@unittest.skipUnless(HAVE_LANGGRAPH, "langgraph is not installed")
class DeliveryLoopTest(unittest.TestCase):
    def cfg(self, name):
        return {"configurable": {"thread_id": name}}

    def test_fix_round_then_merge(self):
        app = dl.build(lambda s: ["finding"] if s["round"] == 1 else [])
        cfg = self.cfg("fix")
        app.invoke({"spec": "1"}, cfg)
        waits = drive(app, cfg)
        v = app.get_state(cfg).values
        self.assertEqual((v["round"], v["verdict"], v["commit"]), (2, "merged", "c000002"))
        self.assertEqual([w["waiting_for"] for w in waits], ["runner", "runner", "person"])
        self.assertEqual(waits[-1]["reason"], "clean review")

    def test_person_can_reject_a_clean_review(self):
        app = dl.build(lambda s: [])
        cfg = self.cfg("reject")
        app.invoke({"spec": "2"}, cfg)
        drive(app, cfg, person="reject")
        v = app.get_state(cfg).values
        self.assertEqual((v["round"], v["verdict"]), (1, "rejected"))

    def test_loop_that_does_not_converge_goes_to_a_person(self):
        app = dl.build(lambda s: ["still broken"])
        cfg = self.cfg("stuck")
        app.invoke({"spec": "3"}, cfg)
        waits = drive(app, cfg, person="reject")
        v = app.get_state(cfg).values
        self.assertEqual(v["round"], dl.MAX_ROUNDS)
        self.assertEqual(waits[-1]["reason"], f"not converged after {dl.MAX_ROUNDS} rounds")
        self.assertEqual(waits[-1]["findings"], ["still broken"])

    def test_parked_run_resumes_from_the_checkpointer_in_a_new_app(self):
        saver = MemorySaver()
        reviewer = lambda s: []
        cfg = self.cfg("restart")
        dl.build(reviewer, saver).invoke({"spec": "4"}, cfg)       # parks waiting for the runner
        fresh = dl.build(reviewer, saver)                          # a new object, the same store
        self.assertEqual(dl.waiting_for(fresh, cfg)["waiting_for"], "runner")
        drive(fresh, cfg)
        self.assertEqual(fresh.get_state(cfg).values["verdict"], "merged")

    def test_state_holds_pointers_only(self):
        app = dl.build(lambda s: [])
        cfg = self.cfg("pointers")
        app.invoke({"spec": "5"}, cfg)
        drive(app, cfg)
        v = app.get_state(cfg).values
        self.assertEqual(set(v), {"spec", "round", "branch", "commit", "findings", "verdict", "log"})
        self.assertEqual(v["branch"], "spec/5-r1")


if __name__ == "__main__":
    unittest.main()
