"""The lab drives real packages; these check the wiring, not the packages."""

import asyncio

import boot  # noqa: F401
import bench


def test_vector_search_finds_what_exact_search_finds():
    bench.hnsw_build()
    hits = [bench.hnsw_search(x / 10, y / 10, ef=40) for x in range(1, 10, 2) for y in range(1, 10, 2)]
    assert sum(h["recall"] for h in hits) / len(hits) > .95
    assert all(h["compared"] < h["of"] for h in hits)
    assert [s["layer"] for s in hits[0]["trace"]] == sorted((s["layer"] for s in hits[0]["trace"]), reverse=True)


def test_gateway_moves_traffic_and_recovers():
    async def story():
        await bench.gateway("reset")
        first = await bench.gateway("send")
        await bench.gateway("close", "primary")
        during = [await bench.gateway("send") for _ in range(4)]
        await bench.gateway("open", "primary")
        await bench.gateway("wait", seconds=13)
        return first, during, await bench.gateway("send")

    first, during, after = asyncio.run(story())
    assert first["served"] == "primary"
    assert {d["served"] for d in during} == {"backup"} and during[-1]["breakers"]["primary"] == "open"
    assert during[-1]["attempts"][0]["outcome"] == "skipped_circuit_open"
    assert after["served"] == "primary" and after["breakers"]["primary"] == "closed"
    assert after["answered"] == after["n"]


def test_gateway_charges_nothing_when_everything_is_down():
    async def story():
        await bench.gateway("reset")
        for lane in ("primary", "backup", "local"):
            await bench.gateway("close", lane)
        return await bench.gateway("send")

    result = asyncio.run(story())
    assert result["served"] is None and result["spent"] == 0


def test_optimizer_is_never_worse_on_its_own_objective():
    for seed in (3, 7, 19):
        day = bench.dispatch(seed)
        assert day["after"]["late_min"] <= day["before"]["late_min"]


def test_drift_grows_with_the_shift():
    calm, moved = bench.drift(0), bench.drift(1.2)
    assert calm["psi"] < calm["limits"]["psi_warn"] < moved["limits"]["psi_alert"] < moved["psi"]


def test_floorplan_is_legal_and_shorter():
    plan = bench.floorplan(iterations=6000)
    assert plan["legal"] and plan["to"] < plan["from"]
    assert all(len(f["at"]) == len(plan["blocks"]) for f in plan["frames"])
