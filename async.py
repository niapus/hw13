import asyncio
import random
import time
from pytest import MonkeyPatch


async def fake_api(request_id):
    delay = random.uniform(0.1, 2.0)
    await asyncio.sleep(delay)
    if random.random() < 0.1:
        raise ConnectionError(f"запрос {request_id}: сервер вернул 500")
    return {"id": request_id, "delay": round(delay, 2)}


async def fetch_with_retry(request_id, semaphore, stats):
    delays = (0.1, 0.2, 0.4)
    for attempt in range(len(delays) + 1):
        try:
            async with semaphore:
                return await asyncio.wait_for(fake_api(request_id), timeout=1.0)
        except (ConnectionError, asyncio.TimeoutError) as exc:
            if attempt == len(delays):
                return {"id": request_id, "error": str(exc) or "timeout"}
            stats["retries"] += 1
            await asyncio.sleep(delays[attempt])


async def main(total_requests):
    start = time.perf_counter()
    semaphore = asyncio.Semaphore(5)
    stats = {"retries": 0}

    tasks = [fetch_with_retry(i, semaphore, stats) for i in range(total_requests)]
    results = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - start
    failed = sum(1 for r in results if "error" in r)
    succeeded = total_requests - failed

    print(f"Успешных: {succeeded}")
    print(f"Упало окончательно: {failed}")
    print(f"Всего повторов: {stats['retries']}")
    print(f"Общее время: {elapsed:.2f} сек")

    return results, stats


if __name__ == "__main__":
    asyncio.run(main(50))

    active = 0
    max_active = 0

    async def track_active(request_id):
        global active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.05)
        active -= 1
        return {"id": request_id, "delay": 0.05}

    mp = MonkeyPatch()
    mp.setitem(globals(), "fake_api", track_active)
    asyncio.run(main(30))
    assert max_active <= 5

    attempts_count = 0

    async def fake_api_error(request_id):
        global attempts_count
        attempts_count += 1
        if attempts_count < 3:
            raise ConnectionError("Ошибка")
        return {"id": request_id, "delay": 0.01}

    mp.setitem(globals(), "fake_api", fake_api_error)
    res = asyncio.run(fetch_with_retry(1, asyncio.Semaphore(5), {"retries": 0}))
    assert res == {"id": 1, "delay": 0.01}
    assert attempts_count == 3
