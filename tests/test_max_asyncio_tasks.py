def test_max_asyncio_tasks(pytester):
    pytester.makepyfile(
        """
        import asyncio

        import pytest

        # keeps track of all the tests currently executing
        concurrent = set()


        @pytest.mark.parametrize("x", range(4))
        @pytest.mark.asyncio_cooperative
        async def test_concurrent(x: int) -> None:
            concurrent.add(x)
            assert len(concurrent) <= 2

            await asyncio.sleep(1)

            concurrent.remove(x)
    """
    )

    result = pytester.runpytest("--max-asyncio-tasks=2")

    result.assert_outcomes(passed=4)


def test_refills_all_available_slots(pytester):
    pytester.makepyfile(
        """
        import asyncio

        import pytest

        concurrent = set()
        release_initial_batch = asyncio.Event()
        all_replacements_started = asyncio.Event()
        replacement_pool_sizes = []
        replacements_started = 0


        @pytest.mark.parametrize("x", range(7))
        @pytest.mark.asyncio_cooperative
        async def test_concurrent(x: int) -> None:
            global replacements_started

            concurrent.add(x)

            if x < 3:
                await release_initial_batch.wait()
            elif x == 3:
                release_initial_batch.set()
                await all_replacements_started.wait()
                assert max(replacement_pool_sizes) == 4
            else:
                # Let every replacement scheduled in this iteration start
                # before recording the size of the active pool.
                await asyncio.sleep(0)
                replacement_pool_sizes.append(len(concurrent))
                concurrent.remove(x)
                replacements_started += 1
                if replacements_started == 3:
                    all_replacements_started.set()
                return

            concurrent.remove(x)
        """
    )

    result = pytester.runpytest("--max-asyncio-tasks=4")

    result.assert_outcomes(passed=7)
