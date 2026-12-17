# Python Mission 3: Neighbourhood Library (OOP + File + Error Handling)

import csv
import json
import logging
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "library.json"
LOG_FILE = BASE_DIR / "library.log"
FINES_CSV = BASE_DIR / "fines.csv"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M",
    encoding="utf-8",
)

FREE_DAYS = 14
FINE_PER_DAY = 5


def tk(amount):
    """Show 15.0 as 15 and 2.5 as 2.5"""
    return f"{amount:g}"


# 1. Book
class Book:
    def __init__(self, title, author, copies):
        self.title = title
        self.author = author
        self.copies = copies

    def to_dict(self):
        return {"title": self.title, "author": self.author, "copies": self.copies}


# 2. Member and StudentMember
class Member:
    limit = 3
    kind = "member"

    def __init__(self, name, borrowed=None, total_fine=0):
        self.name = name
        self.borrowed = borrowed if borrowed is not None else []
        self.total_fine = total_fine  # bonus: total fine paid so far

    def fine(self, days):
        late_days = max(0, days - FREE_DAYS)
        return late_days * FINE_PER_DAY

    def to_dict(self):
        return {
            "name": self.name,
            "type": self.kind,
            "borrowed": self.borrowed,
            "total_fine": self.total_fine,
        }


class StudentMember(Member):
    limit = 2
    kind = "student"

    def fine(self, days):
        return super().fine(days) / 2


# 3. Custom exceptions
class LibraryError(Exception):
    pass


class BookNotAvailable(LibraryError):
    pass


class LimitExceeded(LibraryError):
    pass


class NotBorrowed(LibraryError):
    pass


# 4. Library
class Library:
    MEMBER_CLASSES = {"member": Member, "student": StudentMember}

    def __init__(self):
        self.books = {}    # title -> Book
        self.members = {}  # name -> Member

    def add_book(self, book):
        self.books[book.title] = book

    def add_member(self, member):
        self.members[member.name] = member

    def get_member(self, name):
        if name not in self.members:
            raise LibraryError(f"No member named {name}")
        return self.members[name]

    def borrow(self, member, title):
        book = self.books.get(title)
        if book is None or book.copies == 0:
            raise BookNotAvailable(f"{title} is not in the library right now")
        if len(member.borrowed) >= member.limit:
            raise LimitExceeded(
                f"{member.name} cannot borrow more than {member.limit} books at a time"
            )
        book.copies -= 1
        member.borrowed.append(title)
        logging.info(f"BORROW | {member.name} | {title}")

    def return_book(self, member, title, days):
        if title not in member.borrowed:
            raise NotBorrowed(f"{member.name} has not borrowed {title}")
        member.borrowed.remove(title)
        self.books[title].copies += 1
        fine = member.fine(days)
        member.total_fine += fine
        logging.info(f"RETURN | {member.name} | {title} | {days} days | fine Tk {tk(fine)}")
        return fine

    def total_fines(self):
        return sum(m.total_fine for m in self.members.values())

    # Save / load
    def save(self):
        data = {
            "books": [b.to_dict() for b in self.books.values()],
            "members": [m.to_dict() for m in self.members.values()],
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls):
        library = cls()
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            library.load_starting_data()
            library.save()
            return library
        except json.JSONDecodeError:
            print("library.json is corrupted, starting with the default data")
            library.load_starting_data()
            return library

        for b in data["books"]:
            library.add_book(Book(b["title"], b["author"], b["copies"]))
        for m in data["members"]:
            member_class = cls.MEMBER_CLASSES[m["type"]]  # pick the right class
            library.add_member(member_class(m["name"], m["borrowed"], m["total_fine"]))
        return library

    def load_starting_data(self):
        self.add_book(Book("Pather Panchali", "Bibhutibhushan Bandyopadhyay", 2))
        self.add_book(Book("Himu", "Humayun Ahmed", 1))
        self.add_book(Book("Feluda Samagra", "Satyajit Ray", 1))
        self.add_member(Member("Karim"))
        self.add_member(StudentMember("Nila"))

    # Status
    def show_books(self):
        for book in self.books.values():
            print(f"{book.title} ({book.author}) - copies: {book.copies}")

    def show_members(self):
        for m in self.members.values():
            books = ", ".join(m.borrowed) if m.borrowed else "none"
            print(f"{m.name} ({m.kind}) | {len(m.borrowed)}/{m.limit} books: {books} "
                  f"| fines paid: Tk {tk(m.total_fine)}")
        print(f"-> Total fines collected: Tk {tk(self.total_fines())}")

    # Bonus: fines.csv
    def export_fines(self):
        with open(FINES_CSV, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Type", "Total Fine"])
            for m in self.members.values():
                writer.writerow([m.name, m.kind, tk(m.total_fine)])
        print(f"Saved: {FINES_CSV.name}")


# 6. Menu
def main():
    library = Library.load()

    while True:
        print("\n===== Neighbourhood Library =====")
        print("1. Borrow a book")
        print("2. Return a book")
        print("3. Book status")
        print("4. Member status")
        print("5. Export fines.csv (bonus)")
        print("0. Exit")
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                member = library.get_member(input("Member name: ").strip())
                title = input("Book title: ").strip()
                library.borrow(member, title)
                print(f"Done! {member.name} borrowed {title}")

            elif choice == "2":
                member = library.get_member(input("Member name: ").strip())
                title = input("Book title: ").strip()
                days = int(input("Returned after how many days: ").strip())
                if days < 0:
                    raise ValueError
                fine = library.return_book(member, title, days)
                print(f"{title} returned. Fine: Tk {tk(fine)}")

            elif choice == "3":
                library.show_books()

            elif choice == "4":
                library.show_members()

            elif choice == "5":
                library.export_fines()

            elif choice == "0":
                print("Goodbye!")
                break

            else:
                print("Please choose 0-5")

        except LibraryError as e:  # catches all three custom errors
            print(f"{type(e).__name__}: {e}")
            logging.warning(f"{type(e).__name__}: {e}")
        except ValueError:
            print("Days must be a whole number (e.g. 20)")

        library.save()  # save after every action


if __name__ == "__main__":
    main()