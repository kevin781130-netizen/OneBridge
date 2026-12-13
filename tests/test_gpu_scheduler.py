from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from onebridge.gpu_scheduler import GPUConflict, GPULeaseStore, GPUMemory, nvidia_memory


GPU = "GPU-5090-test"


def enqueue(store, name, engine="lmstudio", gpu=GPU, min_free=12000):
    return store.enqueue(name, gpu_uuid=gpu, engine=engine,
                         model="model-a", min_free_mib=min_free)


def test_fifo_restart_and_independent_device(tmp_path):
    path = tmp_path / "gpu.db"
    store = GPULeaseStore(path)
    enqueue(store, "text")
    enqueue(store, "video", "comfyui")
    enqueue(store, "other", gpu="GPU-other")
    assert store.claim("video") is None
    text = store.claim("text")
    assert text and text.token
    assert GPULeaseStore(path).claim("text") is None
    assert GPULeaseStore(path).claim("video") is None
    assert store.claim("other") is not None
    assert not store.release("text", "wrong", work_stopped=True)
    assert not store.release("text", text.token, work_stopped=False)
    assert store.release("text", text.token, work_stopped=True)
    assert GPULeaseStore(path).claim("video") is not None


def test_concurrent_claim_only_one_owner(tmp_path):
    path = tmp_path / "gpu.db"
    store = GPULeaseStore(path)
    enqueue(store, "one")
    def claim(_):
        return GPULeaseStore(path).claim("one")
    with ThreadPoolExecutor(max_workers=8) as pool:
        claims = list(pool.map(claim, range(16)))
    assert sum(c is not None for c in claims) == 1


def test_expiry_quarantines_not_reclaims(tmp_path):
    now = [100.0]
    store = GPULeaseStore(tmp_path / "gpu.db", clock=lambda: now[0])
    enqueue(store, "text")
    enqueue(store, "image", "comfyui")
    lease = store.claim("text", ttl=10)
    now[0] = 105
    assert store.heartbeat("text", lease.token, ttl=10)
    now[0] = 115
    assert not store.heartbeat("text", lease.token)
    assert store.get("text").state == "quarantined"
    assert not store.release("text", lease.token, work_stopped=True)
    assert store.claim("image") is None
    assert not store.reconcile("text", lease.token, confirmed_idle=False)
    assert not store.reconcile("text", "wrong", confirmed_idle=True)
    assert store.reconcile("text", lease.token, confirmed_idle=True)
    assert store.claim("image") is not None


def test_idempotency_and_cancel(tmp_path):
    store = GPULeaseStore(tmp_path / "gpu.db")
    assert enqueue(store, "text") == enqueue(store, "text")
    with pytest.raises(GPUConflict, match="idempotency_payload_mismatch"):
        enqueue(store, "text", "strata")
    assert store.cancel("text")
    assert store.claim("text") is None
    enqueue(store, "video", "comfyui")
    assert store.claim("video")
    assert not store.cancel("video")


def test_memory_admission(tmp_path):
    store = GPULeaseStore(tmp_path / "gpu.db")
    enqueue(store, "text")
    lease = store.claim("text")
    with pytest.raises(GPUConflict, match="insufficient_vram"):
        store.verify_capacity("text", lease.token, lambda gpu: GPUMemory(gpu, 32768, 1000))
    with pytest.raises(GPUConflict, match="invalid_gpu_memory"):
        store.verify_capacity("text", lease.token, lambda gpu: GPUMemory("GPU-wrong", 32768, 20000))
    assert store.verify_capacity("text", lease.token,
                                 lambda gpu: GPUMemory(gpu, 32768, 20000)).free_mib == 20000
    with pytest.raises(GPUConflict, match="lease_not_active"):
        store.verify_capacity("text", "wrong")


def test_expired_during_probe(tmp_path):
    now = [100.0]
    store = GPULeaseStore(tmp_path / "gpu.db", clock=lambda: now[0])
    enqueue(store, "text")
    lease = store.claim("text", ttl=1)
    def probe(gpu):
        now[0] = 102
        return GPUMemory(gpu, 32768, 32768)
    with pytest.raises(GPUConflict, match="lease_not_active"):
        store.verify_capacity("text", lease.token, probe)
    assert store.get("text").state == "quarantined"


def test_nvidia_probe(monkeypatch):
    def run(argv, **kwargs):
        assert argv[0] == "nvidia-smi"
        assert kwargs["shell"] is False and kwargs["check"] is True
        return SimpleNamespace(stdout="GPU-other, 16384, 15000\nGPU-5090-test, 32768, 20000\n")
    monkeypatch.setattr("onebridge.gpu_scheduler.subprocess.run", run)
    assert nvidia_memory(GPU) == GPUMemory(GPU, 32768, 20000)
    with pytest.raises(GPUConflict, match="gpu_telemetry_unavailable"):
        nvidia_memory("GPU-missing")
