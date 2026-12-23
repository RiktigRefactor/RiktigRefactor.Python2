import pytest

from riktigrefactor_py2.interpreter import Python27


@pytest.fixture(scope="session")
def python27() -> Python27:
    return Python27()
