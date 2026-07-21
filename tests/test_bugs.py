import time


def test_cached_function_can_handle_kwargs(testdir):
    testdir.makepyfile(
        """
        import pytest


        @pytest.mark.asyncio_cooperative
        async def test_a(pytestconfig):
            pass


        def test_b(pytestconfig):
            pass

    """
    )
    result = testdir.runpytest()
    result.assert_outcomes(passed=2)


def test_scheduler_sleeps_while_waiting_for_tests(testdir):
    """The scheduling loop must block in asyncio.wait until a test completes,
    not busy-spin with an expired timeout (issue: elapsed/timeout operands were flipped)."""
    testdir.makepyfile(
        """
        import asyncio
        import pytest


        @pytest.mark.asyncio_cooperative
        async def test_sleep():
            await asyncio.sleep(3)
    """
    )
    start = time.process_time()
    result = testdir.runpytest()
    cpu_time = time.process_time() - start
    result.assert_outcomes(passed=1)
    assert cpu_time < 1.5, f"scheduler burned {cpu_time:.1f}s CPU while the only test was sleeping"
