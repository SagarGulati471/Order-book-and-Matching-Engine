---
name: run-orderbook-tests
description: Run the order book and matching engine regression tests locally or in CI.
---

# Run the order book tests

Use Python 3.10 or newer. From the repository root, with your virtual environment active:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

To run only the symbol-isolation regression:

```sh
python -m unittest discover -s tests -v -k matches_only_within_the_same_symbol
```

In Jenkins, run the same commands from the checkout root in the same Python environment. A failing test exits nonzero; let that status fail the build. No services or network access are needed to run the suite after installing dependencies.

Write new tests with `unittest.TestCase` in a `test_*.py` file under this folder. Use explicit orders and a fresh book per test so results don't depend on the simulator, timestamps, or test order. Assert the resulting trades and resting quantities, not the console output.
