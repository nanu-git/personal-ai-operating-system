import pytest

from services.chunking_services import create_chunks


def test_create_chunks_splits_text_into_expected_chunks():
    pages = [
        {
            "page_number": 1,
            "text": "one two three four five"
        }
    ]

    result = create_chunks(pages, chunk_size=3, overlap=1)

    assert result == [
        {"text": "one two three", "page_number": 1},
        {"text": "three four five", "page_number": 1},
    ]


def test_create_chunks_preserves_page_numbers():
    pages = [
        {"page_number": 1, "text": "one two three"},
        {"page_number": 2, "text": "four five six"},
    ]

    result = create_chunks(pages, chunk_size=3, overlap=1)

    assert result == [
        {"text": "one two three", "page_number": 1},
        {"text": "four five six", "page_number": 2},
    ]


def test_create_chunks_skips_empty_pages():
    pages = [
        {"page_number": 1, "text": ""},
        {"page_number": 2, "text": "   "},
        {"page_number": 3, "text": "hello world"},
    ]

    result = create_chunks(pages, chunk_size=3, overlap=1)

    assert result == [
        {"text": "hello world", "page_number": 3}
    ]


def test_create_chunks_returns_empty_list_for_no_pages():
    assert create_chunks([]) == []



@pytest.mark.parametrize(
    "chunk_size, overlap",
    [
        (0, 0),
        (-1, 0),
        (3, -1),
        (3, 3),
        (3, 4),
    ],
)
def test_create_chunks_rejects_invalid_configuration(chunk_size, overlap):
    pages = [{"page_number": 1, "text": "one two three"}]

    with pytest.raises(ValueError):
        create_chunks(pages, chunk_size=chunk_size, overlap=overlap)


@pytest.mark.parametrize(
    "chunk_size, overlap",
    [
        (3.5, 1),
        (3, 1.5),
        (True, 0),
        (3, False),
    ],
)
def test_create_chunks_rejects_non_integer_configuration(chunk_size, overlap):
    pages = [{"page_number": 1, "text": "one two three"}]

    with pytest.raises(TypeError):
        create_chunks(pages, chunk_size=chunk_size, overlap=overlap)
