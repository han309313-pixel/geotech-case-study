from src.checks import is_valid_lat, is_valid_ip

def test_latitude():
    assert not is_valid_lat(-92.25)
    assert is_valid_lat(10.77)

def test_ip():
    assert not is_valid_ip("156.33.341.9")
    assert is_valid_ip("118.69.35.205")