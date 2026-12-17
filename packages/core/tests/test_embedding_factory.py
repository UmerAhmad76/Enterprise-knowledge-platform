import pytest

from core.embeddings.factory import build_embedder


def test_factory_validates_provider_and_dimension():
    assert len(build_embedder("fake", 16).embed_query("hello")) == 16
    with pytest.raises(ValueError):
        build_embedder("other", 64)
    with pytest.raises(ValueError):
        build_embedder("bge", 64)
    with pytest.raises(ValueError):
        build_embedder("fake", 0)
