from humanize import human_bytes
def test_bytes():
    assert human_bytes(0) == "0 B"
    assert human_bytes(999) == "999 B"
def test_kib():
    assert human_bytes(1024) == "1.0 KiB"
    assert human_bytes(1536) == "1.5 KiB"
def test_large():
    assert human_bytes(1024**3) == "1.0 GiB"
    assert human_bytes(1024**5) == "1.0 PiB"
def test_negative():
    assert human_bytes(-1024) == "-1.0 KiB"
def test_rounding():
    assert human_bytes(1023) == "1023 B"
    assert human_bytes(1024*1023) == "1023.0 KiB"
