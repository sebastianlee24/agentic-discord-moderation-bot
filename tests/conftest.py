import pytest


class FakeStructuredModel:
    def __init__(self) -> None:
        self.result: object | None = None
        self.error: Exception | None = None
        self.calls: list[object] = []

    async def ainvoke(self, messages: object) -> object | None:
        self.calls.append(messages)
        if self.error is not None:
            raise self.error
        return self.result


@pytest.fixture
def fake_structured_model() -> FakeStructuredModel:
    return FakeStructuredModel()
