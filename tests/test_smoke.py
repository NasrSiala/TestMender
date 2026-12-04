def test_package_is_importable():
    import testmender

    assert testmender.__name__ == "testmender"
