from datetime import datetime, date

# def calculate_age(birth_date: date) -> int:
#     today = datetime.today().date()
#     return today.year - birth_date.year - (
#         (today.month, today.day) < (birth_date.month, birth_date.day)
#     )

def get_age_group(age: int) -> str:
    if age < 19 or age > 34:
        return "비해당"
    start = 19 + ((age - 19) // 5) * 5
    end = start + 4
    return f"{start}-{end}"


def calculate_age(birth_date: date) -> int:
    today = date.today()
    age = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age