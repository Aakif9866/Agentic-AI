def calculate_average(numbers):
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)


def get_user_name(user):
    return ((user or {}).get("name") or "").upper()


if __name__ == "__main__":
    assert calculate_average([]) == 0.0
    assert calculate_average([1, 2, 3]) == 2
    assert get_user_name({"name": "ada"}) == "ADA"
    assert get_user_name({}) == ""
    assert get_user_name(None) == ""
    assert get_user_name({"name": None}) == ""
    print("ok")
