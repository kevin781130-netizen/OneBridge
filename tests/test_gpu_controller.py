from concurrent.futures import ThreadPoolExecutor
import threading

import pytest

from onebridge.gpu_controller import GPUStageController
from onebridge.gpu_scheduler import GPUConflict, GPULeaseStore, GPUMemory

GPU = "GPU-test"


class Driver:
    def __init__(self, *, fail=None):
        self.calls = []
        self.fail = fail

    def step(self, name, guard):
        guard()
        self.calls.append(name)
        if self.fail == name:
            raise RuntimeError("secret-token")

    def prepare(self, job, guard):
        self.step("prepare", guard)

    def idle(self, job, guard):
        self.step("idle", guard)
        return True

    def load(self, job, guard):
        self.step("load", guard)

    def ready(self, job, guard):
        self.step("ready", guard)
        return True

    def run(self, job, payload, guard):
        self.step("run", guard)
        return {"artifact": payload["name"]}

    def cleanup(self, job, guard):
        self.step("cleanup", guard)


def controller(path, driver, **kwargs):
    return GPUStageController(GPULeaseStore(path), drivers={"text": driver, "video": driver},
                              authority_guard=lambda: None,
                              probe=lambda gpu: GPUMemory(gpu, 32000, 28000),
                              **kwargs)


def submit(c, name, engine="text", **kwargs):
    return c.submit(name, gpu_uuid=GPU, engine=engine, model="model",
                    min_free_mib=12000, payload={"name": name}, **kwargs)


def test_durable_handoff(tmp_path):
    path = tmp_path / "lease.db"
    d = Driver()
    c = controller(path, d)
    submit(c, "text")
    submit(c, "video", "video")
    assert c.run_once(GPU) == "text"
    assert c.status("text").result == {"artifact": "text"}
    assert c.status("text").lease_state == "released"
    c2 = controller(path, d)
    assert c2.run_once(GPU) == "video"
    assert c2.status("video").phase == "succeeded"
    assert c2.run_once(GPU) is None
    assert d.calls == ["prepare", "idle", "load", "ready", "run", "cleanup", "idle"] * 2


@pytest.mark.parametrize("phase", ["prepare", "load", "ready", "run", "cleanup"])
def test_failure_quarantines(tmp_path, phase):
    d = Driver(fail=phase)
    c = controller(tmp_path / "lease.db", d)
    submit(c, "text")
    submit(c, "next", "video")
    assert c.run_once(GPU) == "text"
    status = c.status("text")
    assert status.phase == "blocked" and status.lease_state == "quarantined"
    assert "secret-token" not in status.error
    assert status.result is None
    assert c.run_once(GPU) is None
    assert c.status("next").phase == "queued"


def test_post_cleanup_memory_failure(tmp_path):
    samples = iter([28000, 100])
    d = Driver()
    c = GPUStageController(GPULeaseStore(tmp_path / "db"), drivers={"text": d},
                           authority_guard=lambda: None,
                           probe=lambda gpu: GPUMemory(gpu, 32000, next(samples)))
    submit(c, "text")
    c.run_once(GPU)
    assert c.status("text").lease_state == "quarantined"
    assert c.status("text").result is None


def test_idempotency_and_atomic_registration(tmp_path):
    c = controller(tmp_path / "db", Driver())
    assert submit(c, "x") == submit(c, "x")
    with pytest.raises(GPUConflict, match="idempotency"):
        c.submit("x", gpu_uuid=GPU, engine="text", model="model",
                 min_free_mib=12000, payload={"name": "changed"})
    assert c.cancel_queued("x")
    assert c.status("x").phase == "canceled"
    assert c.run_once(GPU) is None


def test_existing_non_controller_request_refused(tmp_path):
    c = controller(tmp_path / "db", Driver())
    c.store.enqueue("x", gpu_uuid=GPU, engine="text", model="model", min_free_mib=12000)
    with pytest.raises(GPUConflict, match="other_client"):
        submit(c, "x")


def test_crash_after_claim_never_replays(tmp_path):
    now = [100.0]
    store = GPULeaseStore(tmp_path / "db", clock=lambda: now[0])
    d = Driver()
    c = GPUStageController(store, drivers={"text": d}, authority_guard=lambda: None)
    submit(c, "x")
    submit(c, "y")
    assert store.claim("x", ttl=1)
    now[0] = 102
    assert c.status("x").phase == "blocked"
    assert c.run_once(GPU) is None
    assert d.calls == []


def test_concurrent_controller_only_one_execution(tmp_path):
    path = tmp_path / "db"
    d = Driver()
    c = controller(path, d)
    submit(c, "x")
    workers = [controller(path, d) for _ in range(4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda worker: worker.run_once(GPU), workers))
    assert results.count("x") == 1
    assert d.calls.count("run") == 1


def test_authority_loss_during_execution(tmp_path):
    allowed = [True]
    def authority():
        if not allowed[0]:
            raise GPUConflict("authority_lost")
    class Lost(Driver):
        def run(self, job, payload, guard):
            super().run(job, payload, guard)
            allowed[0] = False
            return {"artifact": "x"}
    d = Lost()
    c = GPUStageController(GPULeaseStore(tmp_path / "db"), drivers={"text": d},
                           authority_guard=authority,
                           probe=lambda gpu: GPUMemory(gpu, 32000, 28000))
    submit(c, "x")
    c.run_once(GPU)
    assert c.status("x").phase == "blocked"
    assert "cleanup" not in d.calls


def test_stop_idle_loop(tmp_path):
    c = controller(tmp_path / "db", Driver())
    stop = threading.Event()
    stop.set()
    c.serve(GPU, stop=stop)
