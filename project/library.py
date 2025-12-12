# ================================================
# LIBRARY MANAGEMENT SYSTEM - FINAL WORKING VERSION
# Fixed all syntax errors | Works on Windows/Linux/macOS
# ================================================

import mysql.connector
from datetime import datetime
import getpass
import sys

conn = None
cursor = None

def connect_db():
    global conn, cursor
    print("\n" + "="*50)
    print("   LIBRARY MANAGEMENT SYSTEM")
    print("="*50)
    print("\nMySQL Connection")
    host = input("Host     [localhost]: ").strip() or "localhost"
    user = input("Username [root]:      ").strip() or "root"
    password = getpass.getpass("Password : ")

    try:
        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database="library_db"
        )
        cursor = conn.cursor()
        print("\nConnected successfully!\n")
        return True
    except mysql.connector.Error as err:
        print(f"\nConnection failed: {err}")
        if err.errno == 1045:
            print("Wrong username or password!")
        elif err.errno == 1049:
            print("Database 'library_db' does not exist.")
            print("Run option 0 first to create it.")
        return False

def setup_database():
    print("\nCreating database and tables...")
    host = input("Host [localhost]: ") or "localhost"
    user = input("User [root]: ") or "root"
    password = getpass.getpass("Password: ")

    try:
        temp_conn = mysql.connector.connect(host=host, user=user, password=password)
        c = temp_conn.cursor()
        c.execute("CREATE DATABASE IF NOT EXISTS library_db")
        c.execute("USE library_db")

        c.execute('''
            CREATE TABLE IF NOT EXISTS books (
                book_id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                author VARCHAR(255) NOT NULL,
                category VARCHAR(100),
                quantity INT DEFAULT 0
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                phone VARCHAR(20)
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS issued_books (
                issue_id INT AUTO_INCREMENT PRIMARY KEY,
                book_id INT,
                user_id INT,
                issue_date DATE NOT NULL,
                return_date DATE DEFAULT NULL,
                FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        ''')

        # Add sample data
        c.execute("SELECT COUNT(*) FROM books")
        if c.fetchone()[0] == 0:
            sample = [
                ("Python Crash Course", "Eric Matthes", "Programming", 10),
                ("Clean Code", "Robert Martin", "Programming", 5),
                ("Harry Potter", "J.K. Rowling", "Fiction", 15),
                ("1984", "George Orwell", "Fiction", 8)
            ]
            c.executemany("INSERT INTO books (title, author, category, quantity) VALUES (%s, %s, %s, %s)", sample)
            temp_conn.commit()
            print("Sample books added!")

        print("Database setup completed successfully!\n")
        c.close()
        temp_conn.close()
    except Exception as e:
        print(f"Setup failed: {e}")

# ==================== BOOK FUNCTIONS ====================
def add_book():
    title = input("\nEnter title: ").strip()
    author = input("Enter author: ").strip()
    category = input("Enter category: ").strip()
    try:
        qty = int(input("Enter quantity: "))
    except:
        print("Invalid quantity!")
        return
    cursor.execute("INSERT INTO books (title, author, category, quantity) VALUES (%s, %s, %s, %s)",
                   (title, author, category, qty))
    conn.commit()
    print("Book added!")

def view_all_books():
    cursor.execute("SELECT * FROM books")
    rows = cursor.fetchall()
    if not rows:
        print("\nNo books found.")
        return
    print("\n" + "="*90)
    print(f"{'ID':<5} {'Title':<30} {'Author':<20} {'Category':<12} {'Qty'}")
    print("-"*90)
    for row in rows:
        print(f"{row[0]:<5} {row[1]:<30} {row[2]:<20} {row[3]:<12} {row[4]}")
    print("="*90)

def update_book():
    view_all_books()
    try:
        bid = int(input("\nEnter Book ID to update: "))
    except:
        return
    cursor.execute("SELECT * FROM books WHERE book_id = %s", (bid,))
    if not cursor.fetchone():
        print("Book not found!")
        return

    print("Enter new values (leave blank to keep old):")
    title = input("Title: ").strip()
    author = input("Author: ").strip()
    category = input("Category: ").strip()
    qty = input("Quantity: ").strip()

    updates = []
    params = []
    if title:
        updates.append("title = %s")
        params.append(title)
    if author:
        updates.append("author = %s")
        params.append(author)
    if category:
        updates.append("category = %s")
        params.append(category)
    if qty:
        try:
            q = int(qty)
            updates.append("quantity = %s")
            params.append(q)
        except:
            print("Invalid quantity!")
            return

    if updates:
        params.append(bid)
        query = f"UPDATE books SET {', '.join(updates)} WHERE book_id = %s"
        cursor.execute(query, params)
        conn.commit()
        print("Book updated!")
    else:
        print("No changes made.")

def delete_book():
    view_all_books()
    try:
        bid = int(input("\nEnter Book ID to delete: "))
    except:
        return
    confirm = input(f"Delete book {bid}? (y/N): ")
    if confirm.lower() == 'y':
        cursor.execute("DELETE FROM books WHERE book_id = %s", (bid,))
        conn.commit()
        print("Book deleted!")

# ==================== USER FUNCTIONS ====================
def register_user():
    name = input("\nEnter name: ").strip()
    email = input("Enter email: ").strip()
    phone = input("Enter phone (optional): ").strip() or None
    try:
        cursor.execute("INSERT INTO users (name, email, phone) VALUES (%s, %s, %s)", (name, email, phone))
        conn.commit()
        print("User registered!")
    except mysql.connector.errors.IntegrityError:
        print("Email already exists!")

def view_all_users():
    cursor.execute("SELECT * FROM users")
    rows = cursor.fetchall()
    if not rows:
        print("\nNo users.")
        return
    print("\n" + "="*70)
    print(f"{'ID':<5} {'Name':<25} {'Email':<25} {'Phone'}")
    print("-"*70)
    for u in rows:
        phone = u[3] if u[3] else "-"
        print(f"{u[0]:<5} {u[1]:<25} {u[2]:<25} {phone}")

# ==================== ISSUE / RETURN ====================
def issue_book():
    view_all_books()
    try:
        book_id = int(input("\nEnter Book ID to issue: "))
    except:
        return
    view_all_users()
    try:
        user_id = int(input("Enter User ID: "))
    except:
        return

    cursor.execute("SELECT title, quantity FROM books WHERE book_id = %s", (book_id,))
    book = cursor.fetchone()
    if not book:
        print("Book not found!")
        return
    if book[1] <= 0:
        print("Out of stock!")
        return

    cursor.execute("SELECT name FROM users WHERE user_id = %s", (user_id,))
    if not cursor.fetchone():
        print("User not found!")
        return

    today = datetime.today().strftime('%Y-%m-%d')
    cursor.execute("INSERT INTO issued_books (book_id, user_id, issue_date) VALUES (%s, %s, %s)",
                   (book_id, user_id, today))
    cursor.execute("UPDATE books SET quantity = quantity - 1 WHERE book_id = %s", (book_id,))
    conn.commit()
    print(f"Book '{book[0]}' issued on {today}!")

def return_book():
    cursor.execute('''
        SELECT ib.issue_id, b.title, u.name, ib.issue_date
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        JOIN users u ON ib.user_id = u.user_id
        WHERE ib.return_date IS NULL
    ''')
    rows = cursor.fetchall()
    if not rows:
        print("\nNo books currently issued.")
        return

    print("\nCurrently Issued Books:")
    for r in rows:
        print(f"Issue ID: {r[0]} | Book: {r[1]} | User: {r[2]} | Date: {r[3]}")

    try:
        issue_id = int(input("\nEnter Issue ID to return: "))
    except:
        return

    today = datetime.today().strftime('%Y-%m-%d')
    cursor.execute("UPDATE issued_books SET return_date = %s WHERE issue_id = %s", (today, issue_id))
    if cursor.rowcount == 0:
        print("Invalid Issue ID!")
        return

    cursor.execute("SELECT book_id FROM issued_books WHERE issue_id = %s", (issue_id,))
    book_id = cursor.fetchone()[0]
    cursor.execute("UPDATE books SET quantity = quantity + 1 WHERE book_id = %s", (book_id,))
    conn.commit()
    print("Book returned successfully!")

def view_issued_books():
    cursor.execute('''
        SELECT ib.issue_id, b.title, u.name, ib.issue_date, ib.return_date
        FROM issued_books ib
        JOIN books b ON ib.book_id = b.book_id
        JOIN users u ON ib.user_id = u.user_id
        ORDER BY ib.issue_date DESC
    ''')
    rows = cursor.fetchall()
    if not rows:
        print("\nNo issue history.")
        return
    print("\n" + "="*100)
    print(f"{'Issue ID':<10} {'Book':<30} {'User':<20} {'Issue Date':<12} {'Return Date'}")
    print("-"*100)
    for r in rows:
        ret = r[4] if r[4] else "Not Returned"
        print(f"{r[0]:<10} {r[1]:<30} {r[2]:<20} {r[3]:<12} {ret}")

# ==================== MAIN MENU ====================
def main():
    print("Welcome to Library Management System")
    while True:
        print("\n" + "="*50)
        print("1. Add Book          6. View Users")
        print("2. View Books        7. Issue Book")
        print("3. Update Book       8. Return Book")
        print("4. Delete Book       9. View Issued Books")
        print("5. Register User     0. Setup Database (First Time)")
        print("                    10. Exit")
        print("-"*50)
        choice = input("Choose option: ").strip()

        if choice == "0":
            setup_database()
        elif choice in ["1","2","3","4","5","6","7","8","9"]:
            if not conn or not cursor:
                if not connect_db():
                    continue
            if choice == "1": add_book()
            elif choice == "2": view_all_books()
            elif choice == "3": update_book()
            elif choice == "4": delete_book()
            elif choice == "5": register_user()
            elif choice == "6": view_all_users()
            elif choice == "7": issue_book()
            elif choice == "8": return_book()
            elif choice == "9": view_issued_books()
        elif choice == "10":
            print("\nGoodbye!")
            if conn:
                conn.close()
            sys.exit()
        else:
            print("Invalid option!")

if __name__ == "__main__":
    main()