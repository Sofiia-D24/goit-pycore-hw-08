from collections import UserDict
from datetime import datetime, timedelta
import re
import pickle
import os


# === Декоратор для обробки помилок ===
def input_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyError:
            return "Enter user name."
        except ValueError as e:
            return str(e)
        except IndexError:
            return "Enter the argument for the command."
        except Exception as e:
            return f"Error: {str(e)}"
    return wrapper


# === Клас Field ===
class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


# === Клас Name ===
class Name(Field):
    pass


# === Клас Phone ===
class Phone(Field):
    def __init__(self, value):
        if not re.fullmatch(r'\d{10}', value):
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)


# === Клас Birthday ===
class Birthday(Field):
    def __init__(self, value):
        try:
            day, month, year = map(int, value.split('.'))
            date = datetime(year=year, month=month, day=day)
            if date > datetime.now():
                raise ValueError("Birthday cannot be in the future.")
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")
        super().__init__(date)


# === Клас Record ===
class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone_number):
        phone = Phone(phone_number)
        if phone not in self.phones:
            self.phones.append(phone)
        return phone

    def remove_phone(self, phone_number):
        phone = self.find_phone(phone_number)
        if phone:
            self.phones.remove(phone)

    def edit_phone(self, old_phone, new_phone):
        old = self.find_phone(old_phone)
        if not old:
            raise ValueError("Old phone number not found.")
        new = Phone(new_phone)
        index = self.phones.index(old)
        self.phones[index] = new

    def find_phone(self, phone_number):
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, date_str):
        self.birthday = Birthday(date_str)

    def __str__(self):
        phones = '; '.join(p.value for p in self.phones) if self.phones else "no phones"
        birthday = f", birthday: {self.birthday.value.strftime('%d.%m.%Y')}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones}{birthday}"


# === Клас AddressBook ===
class AddressBook(UserDict):
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)

    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        today = datetime.now().date()
        next_week = today + timedelta(days=7)
        upcoming = []

        for record in self.data.values():
            if not record.birthday:
                continue
            bday = record.birthday.value.date()
            birthday_this_year = bday.replace(year=today.year)
            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)

            if today <= birthday_this_year <= next_week:
                congrat_day = birthday_this_year
                if congrat_day.weekday() >= 5:  # якщо субота або неділя
                    days_to_monday = 7 - congrat_day.weekday()
                    congrat_day = congrat_day + timedelta(days=days_to_monday)

                upcoming.append({
                    "name": record.name.value,
                    "congratulation_date": congrat_day.strftime("%Y-%m-%d")
                })

        upcoming.sort(key=lambda x: x["congratulation_date"])
        return upcoming


# === Парсер вводу ===
def parse_input(user_input):
    parts = user_input.strip().split()
    cmd = parts[0].lower() if parts else ""
    args = parts[1:]
    return cmd, args


# === Функції збереження та завантаження ===
FILENAME = "addressbook.pkl"

def save_data(book, filename=FILENAME):
    with open(filename, "wb") as f:
        pickle.dump(book, f)

def load_data(filename=FILENAME):
    if os.path.exists(filename):
        try:
            with open(filename, "rb") as f:
                return pickle.load(f)
        except Exception as e:
            print(f"Error loading data: {e}. Starting with empty address book.")
    return AddressBook()  # Повертаємо нову книгу, якщо файл не існує


# === Обробники команд ===
@input_error
def add_contact(args, book: AddressBook):
    if len(args) < 2:
        raise ValueError("Give me name and phone please.")
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    record.add_phone(phone)
    return message


@input_error
def change_contact(args, book: AddressBook):
    if len(args) != 3:
        raise ValueError("Enter name, old phone, and new phone.")
    name, old_phone, new_phone = args
    record = book.find(name)
    if not record:
        raise KeyError("Contact not found.")
    record.edit_phone(old_phone, new_phone)
    return "Phone number updated."


@input_error
def show_phone(args, book: AddressBook):
    if len(args) != 1:
        raise IndexError("Enter user name.")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError("Contact not found.")
    if not record.phones:
        return f"{name} has no phones."
    return "; ".join(p.value for p in record.phones)


@input_error
def show_all(book: AddressBook):
    if not book.data:
        return "No contacts saved."
    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args, book: AddressBook):
    if len(args) != 2:
        raise ValueError("Enter name and birthday in DD.MM.YYYY format.")
    name, birthday = args
    record = book.find(name)
    if not record:
        raise KeyError("Contact not found. Add contact first.")
    record.add_birthday(birthday)
    return "Birthday added."


@input_error
def show_birthday(args, book: AddressBook):
    if len(args) != 1:
        raise IndexError("Enter user name.")
    name = args[0]
    record = book.find(name)
    if not record:
        raise KeyError("Contact not found.")
    if not record.birthday:
        return f"{name} has no birthday set."
    return record.birthday.value.strftime("%d.%m.%Y")


@input_error
def birthdays(args, book: AddressBook):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next 7 days."
    result = "Upcoming birthdays:\n"
    for item in upcoming:
        date = datetime.strptime(item["congratulation_date"], "%Y-%m-%d").strftime("%d.%m.%Y")
        result += f"{item['name']} -> {date}\n"
    return result.strip()


# === Головна функція ===
def main():
    book = load_data()  # Завантажуємо дані при старті
    print("Welcome to the assistant bot!")
    print(f"Loaded {len(book.data)} contact(s).")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            save_data(book)  # Зберігаємо перед виходом
            print("Address book saved. Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()
