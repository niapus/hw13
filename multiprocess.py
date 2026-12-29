from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import contextmanager
import math
import os
import time


@contextmanager
def timer(label):
    start = time.perf_counter()
    yield
    print(f'{label}: {time.perf_counter() - start:.2f} sec')


def is_prime(n):
    if n < 2 or (n % 2 == 0 and n != 2):
        return False
    max_div = math.isqrt(n)
    for i in range(3, max_div + 1, 2):
        if n % i == 0:
            return False
    return True


def count_primes(start, end):
    counter = 0
    for num in range(start, end):
        if is_prime(num):
            counter += 1
    return counter


def run_thread(n, max_workers, chunks):
    step = max(1, n // chunks)
    starts = range(0, n, step)
    ends = [min(s + step, n) for s in starts]
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return sum(pool.map(count_primes, starts, ends))
    

def run_process(n, max_workers, chunks):
    step = max(1, n // chunks)
    starts = range(0, n, step)
    ends = [min(s + step, n) for s in starts]
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        return sum(pool.map(count_primes, starts, ends))

    

if __name__ == "__main__":
    assert count_primes(0, 100) == 25
    assert count_primes(0, 1000000) == 78498

    test_n = 1000
    assert count_primes(0, test_n) == run_thread(test_n, 4, 10) == run_process(test_n, 4, 10)

    n = 5000000
    cpu = os.cpu_count()

    with timer("Последовательно"):
        res_seq = count_primes(0, n)
    assert res_seq == 348513

    with timer(f"ThreadPoolExecutor"):
        res_thr = run_thread(n, max_workers=12, chunks=200)
    assert res_thr == 348513

    for workers in (2, 4, cpu):
        with timer(f"ProcessPoolExecutor ({workers} процессов)"):
            res_proc = run_process(n, max_workers=workers, chunks=100)
        assert res_proc == 348513

    for chunks_count in (4, 100, 10000):
        with timer(f"ProcessPoolExecutor ({cpu} процессов, {chunks_count} кусков)"):
            res_chunk = run_process(n, max_workers=cpu, chunks=chunks_count)
        assert res_chunk == 348513
