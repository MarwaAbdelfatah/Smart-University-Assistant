import csv


def calculate_average(marks):
    if not marks:
        raise ValueError("No marks were provided.")
    if any(mark < 0 for mark in marks):
        raise ValueError("Marks cannot be negative.")
    return sum(min(mark, 100) for mark in marks) / len(marks)


def get_grade(average):
    if average >= 90:
        return "A"
    if average >= 80:
        return "B"
    if average >= 70:
        return "C"
    if average >= 60:
        return "D"
    return "F"


def calculate_grade(marks):
    if not marks:
        return "No marks were provided."
    for m in marks:
        if m < 0:
            return f"Invalid mark: {m}. Marks cannot be negative."
    average = calculate_average(marks)
    return f"Average: {average:.1f}, Grade: {get_grade(average)}"


#print(calculate_grade([85, 90, 78]))


def process_students(path):
    students = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            marks = []
            for key, value in row.items():
                try:
                    marks.append(float(value))
                except (ValueError, TypeError):
                    pass  # not a number, so it's an ID or name
            if marks:
                avg = calculate_average(marks)
                students.append({
                    "info": list(row.values())[:2],
                    "average": round(avg, 2),
                    "grade": get_grade(avg),
                    "passed": avg >= 60,
                })
    return students


if __name__ == "__main__":
    #for s in process_students("data/marks.csv"):
    #    print(s)
    pass
