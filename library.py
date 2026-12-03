import sqlite3
import hashlib
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

DB_NAME = "bookstore.db"

def hash_password(password: str, salt: str = "bookstore_salt_2024") -> str:
    return hashlib.sha256((password + salt).encode()).hexdigest()

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Authors (
            id_author INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name VARCHAR(150) NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Publishers (
            id_publisher INTEGER PRIMARY KEY AUTOINCREMENT,
            publisher_name VARCHAR(100) NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Genres (
            id_genre INTEGER PRIMARY KEY AUTOINCREMENT,
            genre_name VARCHAR(50) NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Books (
            id_book INTEGER PRIMARY KEY AUTOINCREMENT,
            title VARCHAR(200) NOT NULL,
            id_author INTEGER NOT NULL,
            id_publisher INTEGER NOT NULL,
            id_genre INTEGER NOT NULL,
            release_year INTEGER CHECK(release_year > 0),
            isbn VARCHAR(17) UNIQUE,
            price DECIMAL(10,2) CHECK(price >= 0),
            stock_qty INTEGER CHECK(stock_qty >= 0),
            FOREIGN KEY (id_author) REFERENCES Authors(id_author),
            FOREIGN KEY (id_publisher) REFERENCES Publishers(id_publisher),
            FOREIGN KEY (id_genre) REFERENCES Genres(id_genre)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            id_user INTEGER PRIMARY KEY AUTOINCREMENT,
            login VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(64) NOT NULL,
            role VARCHAR(20) CHECK(role IN ('Admin', 'Manager'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Sales (
            id_sale INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            id_user INTEGER,
            total_sum DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (id_user) REFERENCES Users(id_user)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Sale_Items (
            id_item INTEGER PRIMARY KEY AUTOINCREMENT,
            id_sale INTEGER,
            id_book INTEGER,
            quantity INTEGER CHECK(quantity > 0),
            sale_price DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (id_sale) REFERENCES Sales(id_sale),
            FOREIGN KEY (id_book) REFERENCES Books(id_book)
        )
    """)

    cur.execute("SELECT COUNT(*) FROM Users")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO Users (login, password_hash, role) VALUES (?, ?, ?)",
                    ("admin", hash_password("admin123"), "Admin"))
        cur.execute("INSERT INTO Users (login, password_hash, role) VALUES (?, ?, ?)",
                    ("manager", hash_password("manager123"), "Manager"))

    cur.execute("SELECT COUNT(*) FROM Authors")
    if cur.fetchone()[0] == 0:
        authors = ["Александр Пушкин", "Лев Толстой", "Фёдор Достоевский", "Антон Чехов", "Николай Гоголь"]
        for a in authors:
            cur.execute("INSERT INTO Authors (full_name) VALUES (?)", (a,))
        publishers = ["АСТ", "Эксмо", "Просвещение", "Азбука", "Росмэн"]
        for p in publishers:
            cur.execute("INSERT INTO Publishers (publisher_name) VALUES (?)", (p,))
        genres = ["Классика", "Фантастика", "Детектив", "Поэзия", "Детская"]
        for g in genres:
            cur.execute("INSERT INTO Genres (genre_name) VALUES (?)", (g,))

        sample_books = [
            ("Евгений Онегин", 1, 1, 4, 2020, "978-5-17-123456-7", 450.00, 15),
            ("Война и мир", 2, 2, 1, 2019, "978-5-04-098765-4", 890.00, 8),
            ("Преступление и наказание", 3, 1, 1, 2021, "978-5-699-112233-4", 520.00, 12),
            ("Вишнёвый сад", 4, 3, 1, 2018, "978-5-09-887766-5", 310.00, 20),
            ("Мёртвые души", 5, 2, 1, 2022, "978-5-17-554433-2", 480.00, 5),
        ]
        for b in sample_books:
            cur.execute("""
                INSERT INTO Books (title, id_author, id_publisher, id_genre, release_year, isbn, price, stock_qty)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, b)

    conn.commit()
    conn.close()


class MainApp:
    def __init__(self):
        self.user_id = 1
        self.role = "Admin"
        self.login = "admin"

        self.root = tk.Tk()
        self.root.title("Книжный магазин")
        self.root.geometry("1100x650")
        self.root.minsize(900, 550)

        self.create_menu()
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)

        self.tab_books = ttk.Frame(self.notebook)
        self.tab_sales = ttk.Frame(self.notebook)
        self.tab_refs = ttk.Frame(self.notebook)
        self.tab_reports = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_books, text="Каталог книг")
        self.notebook.add(self.tab_sales, text="Продажи")
        self.notebook.add(self.tab_refs, text="Справочники")
        self.notebook.add(self.tab_reports, text="Отчёты")

        self.build_books_tab()
        self.build_sales_tab()
        self.build_refs_tab()
        self.build_reports_tab()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def create_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Выход", command=self.on_close)
        menubar.add_cascade(label="Файл", menu=file_menu)

        admin_menu = tk.Menu(menubar, tearoff=0)
        admin_menu.add_command(label="Управление пользователями", command=self.manage_users)
        menubar.add_cascade(label="Администрирование", menu=admin_menu)

        self.root.config(menu=menubar)

    def on_close(self):
        if messagebox.askokcancel("Выход", "Закрыть приложение?"):
            self.root.destroy()

    def build_books_tab(self):
        top = ttk.Frame(self.tab_books)
        top.pack(fill="x", padx=5, pady=5)

        ttk.Label(top, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var, width=40)
        search_entry.pack(side="left", padx=5)
        search_entry.bind("<KeyRelease>", lambda e: self.load_books())

        ttk.Button(top, text="Обновить", command=self.load_books).pack(side="left", padx=5)
        ttk.Button(top, text="Добавить книгу", command=self.add_book).pack(side="left", padx=5)
        ttk.Button(top, text="Редактировать", command=self.edit_book).pack(side="left", padx=5)
        ttk.Button(top, text="Удалить", command=self.delete_book).pack(side="left", padx=5)

        cols = ("id", "title", "author", "publisher", "genre", "year", "isbn", "price", "stock")
        self.books_tree = ttk.Treeview(self.tab_books, columns=cols, show="headings", height=20)
        headings = {
            "id": "ID", "title": "Название", "author": "Автор", "publisher": "Издательство",
            "genre": "Жанр", "year": "Год", "isbn": "ISBN", "price": "Цена", "stock": "Остаток"
        }
        widths = {"id": 40, "title": 200, "author": 140, "publisher": 110, "genre": 90,
                  "year": 50, "isbn": 130, "price": 70, "stock": 60}
        for c in cols:
            self.books_tree.heading(c, text=headings[c])
            self.books_tree.column(c, width=widths[c], anchor="center" if c in ("id", "year", "price", "stock") else "w")

        scroll = ttk.Scrollbar(self.tab_books, orient="vertical", command=self.books_tree.yview)
        self.books_tree.configure(yscrollcommand=scroll.set)
        self.books_tree.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        scroll.pack(side="right", fill="y", pady=5)

        self.load_books()

    def load_books(self):
        for i in self.books_tree.get_children():
            self.books_tree.delete(i)
        q = self.search_var.get().strip()
        conn = get_connection()
        cur = conn.cursor()
        if q:
            cur.execute("""
                SELECT b.id_book, b.title, a.full_name, p.publisher_name, g.genre_name,
                       b.release_year, b.isbn, b.price, b.stock_qty
                FROM Books b
                JOIN Authors a ON b.id_author = a.id_author
                JOIN Publishers p ON b.id_publisher = p.id_publisher
                JOIN Genres g ON b.id_genre = g.id_genre
                WHERE b.title LIKE ? OR a.full_name LIKE ? OR b.isbn LIKE ?
                ORDER BY b.title
            """, (f"%{q}%", f"%{q}%", f"%{q}%"))
        else:
            cur.execute("""
                SELECT b.id_book, b.title, a.full_name, p.publisher_name, g.genre_name,
                       b.release_year, b.isbn, b.price, b.stock_qty
                FROM Books b
                JOIN Authors a ON b.id_author = a.id_author
                JOIN Publishers p ON b.id_publisher = p.id_publisher
                JOIN Genres g ON b.id_genre = g.id_genre
                ORDER BY b.title
            """)
        for row in cur.fetchall():
            self.books_tree.insert("", "end", values=row)
        conn.close()

    def get_ref_lists(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id_author, full_name FROM Authors ORDER BY full_name")
        authors = cur.fetchall()
        cur.execute("SELECT id_publisher, publisher_name FROM Publishers ORDER BY publisher_name")
        publishers = cur.fetchall()
        cur.execute("SELECT id_genre, genre_name FROM Genres ORDER BY genre_name")
        genres = cur.fetchall()
        conn.close()
        return authors, publishers, genres

    def add_book(self):
        self.book_form()

    def edit_book(self):
        sel = self.books_tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите книгу")
            return
        book_id = self.books_tree.item(sel[0])["values"][0]
        self.book_form(book_id)

    def book_form(self, book_id=None):
        win = tk.Toplevel(self.root)
        win.title("Редактирование книги" if book_id else "Добавление книги")
        win.geometry("420x380")
        win.transient(self.root)
        win.grab_set()

        authors, publishers, genres = self.get_ref_lists()
        author_map = {name: id_ for id_, name in authors}
        publisher_map = {name: id_ for id_, name in publishers}
        genre_map = {name: id_ for id_, name in genres}

        fields = {}
        labels = ["Название:", "Автор:", "Издательство:", "Жанр:", "Год:", "ISBN:", "Цена:", "Остаток:"]
        for i, lab in enumerate(labels):
            ttk.Label(win, text=lab).grid(row=i, column=0, sticky="e", padx=8, pady=6)

        fields["title"] = ttk.Entry(win, width=35)
        fields["title"].grid(row=0, column=1, pady=6)

        fields["author"] = ttk.Combobox(win, values=[a[1] for a in authors], width=32, state="readonly")
        fields["author"].grid(row=1, column=1, pady=6)

        fields["publisher"] = ttk.Combobox(win, values=[p[1] for p in publishers], width=32, state="readonly")
        fields["publisher"].grid(row=2, column=1, pady=6)

        fields["genre"] = ttk.Combobox(win, values=[g[1] for g in genres], width=32, state="readonly")
        fields["genre"].grid(row=3, column=1, pady=6)

        fields["year"] = ttk.Entry(win, width=35)
        fields["year"].grid(row=4, column=1, pady=6)

        fields["isbn"] = ttk.Entry(win, width=35)
        fields["isbn"].grid(row=5, column=1, pady=6)

        fields["price"] = ttk.Entry(win, width=35)
        fields["price"].grid(row=6, column=1, pady=6)

        fields["stock"] = ttk.Entry(win, width=35)
        fields["stock"].grid(row=7, column=1, pady=6)

        if book_id:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT b.title, a.full_name, p.publisher_name, g.genre_name,
                       b.release_year, b.isbn, b.price, b.stock_qty
                FROM Books b
                JOIN Authors a ON b.id_author = a.id_author
                JOIN Publishers p ON b.id_publisher = p.id_publisher
                JOIN Genres g ON b.id_genre = g.id_genre
                WHERE b.id_book = ?
            """, (book_id,))
            row = cur.fetchone()
            conn.close()
            if row:
                fields["title"].insert(0, row[0])
                fields["author"].set(row[1])
                fields["publisher"].set(row[2])
                fields["genre"].set(row[3])
                fields["year"].insert(0, row[4])
                fields["isbn"].insert(0, row[5] or "")
                fields["price"].insert(0, row[6])
                fields["stock"].insert(0, row[7])

        def save():
            try:
                title = fields["title"].get().strip()
                author_name = fields["author"].get()
                publisher_name = fields["publisher"].get()
                genre_name = fields["genre"].get()
                year = int(fields["year"].get())
                isbn = fields["isbn"].get().strip() or None
                price = float(fields["price"].get().replace(",", "."))
                stock = int(fields["stock"].get())

                if not title or not author_name or not publisher_name or not genre_name:
                    messagebox.showerror("Ошибка", "Заполните все обязательные поля")
                    return
                if year < 1000 or year > 2100:
                    messagebox.showerror("Ошибка", "Некорректный год")
                    return
                if price < 0 or stock < 0:
                    messagebox.showerror("Ошибка", "Цена и остаток не могут быть отрицательными")
                    return

                id_author = author_map[author_name]
                id_publisher = publisher_map[publisher_name]
                id_genre = genre_map[genre_name]

                conn = get_connection()
                cur = conn.cursor()
                if book_id:
                    cur.execute("""
                        UPDATE Books SET title=?, id_author=?, id_publisher=?, id_genre=?,
                        release_year=?, isbn=?, price=?, stock_qty=? WHERE id_book=?
                    """, (title, id_author, id_publisher, id_genre, year, isbn, price, stock, book_id))
                else:
                    cur.execute("""
                        INSERT INTO Books (title, id_author, id_publisher, id_genre, release_year, isbn, price, stock_qty)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (title, id_author, id_publisher, id_genre, year, isbn, price, stock))
                conn.commit()
                conn.close()
                win.destroy()
                self.load_books()
                messagebox.showinfo("Успех", "Книга сохранена")
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректный формат числа (год, цена, остаток)")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        ttk.Button(win, text="Сохранить", command=save).grid(row=8, column=0, columnspan=2, pady=15)

    def delete_book(self):
        sel = self.books_tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите книгу")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить выбранную книгу?"):
            return
        book_id = self.books_tree.item(sel[0])["values"][0]
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("DELETE FROM Books WHERE id_book = ?", (book_id,))
            conn.commit()
            self.load_books()
            messagebox.showinfo("Успех", "Книга удалена")
        except sqlite3.IntegrityError:
            messagebox.showerror("Ошибка", "Нельзя удалить книгу, по которой есть продажи")
        finally:
            conn.close()

    def build_sales_tab(self):
        left = ttk.Frame(self.tab_sales)
        left.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        ttk.Label(left, text="Поиск книги для продажи:", font=("Arial", 10, "bold")).pack(anchor="w")
        self.sale_search = tk.StringVar()
        se = ttk.Entry(left, textvariable=self.sale_search, width=40)
        se.pack(fill="x", pady=3)
        se.bind("<KeyRelease>", lambda e: self.load_sale_books())

        cols = ("id", "title", "author", "price", "stock")
        self.sale_tree = ttk.Treeview(left, columns=cols, show="headings", height=15)
        for c, t, w in zip(cols, ["ID", "Название", "Автор", "Цена", "Остаток"], [40, 220, 140, 70, 60]):
            self.sale_tree.heading(c, text=t)
            self.sale_tree.column(c, width=w)
        self.sale_tree.pack(fill="both", expand=True, pady=5)
        self.sale_tree.bind("<<TreeviewSelect>>", self.on_sale_select)

        right = ttk.Frame(self.tab_sales, padding=10)
        right.pack(side="right", fill="y", padx=10, pady=5)

        ttk.Label(right, text="Оформление продажи", font=("Arial", 11, "bold")).pack(pady=(0, 10))

        ttk.Label(right, text="Выбранная книга:").pack(anchor="w")
        self.selected_book_lbl = ttk.Label(right, text="—", wraplength=200)
        self.selected_book_lbl.pack(anchor="w", pady=3)

        ttk.Label(right, text="Количество:").pack(anchor="w", pady=(10, 0))
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(right, textvariable=self.qty_var, width=10).pack(anchor="w")

        ttk.Button(right, text="Продать", command=self.make_sale).pack(pady=15)

        ttk.Separator(right, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(right, text="Последние продажи:", font=("Arial", 10, "bold")).pack(anchor="w")
        self.last_sales = tk.Text(right, height=12, width=28, state="disabled", font=("Consolas", 9))
        self.last_sales.pack(pady=5)

        self.current_book_id = None
        self.current_book_price = 0
        self.current_book_stock = 0
        self.load_sale_books()
        self.refresh_last_sales()

    def load_sale_books(self):
        for i in self.sale_tree.get_children():
            self.sale_tree.delete(i)
        q = self.sale_search.get().strip()
        conn = get_connection()
        cur = conn.cursor()
        if q:
            cur.execute("""
                SELECT b.id_book, b.title, a.full_name, b.price, b.stock_qty
                FROM Books b JOIN Authors a ON b.id_author = a.id_author
                WHERE (b.title LIKE ? OR a.full_name LIKE ? OR b.isbn LIKE ?) AND b.stock_qty > 0
                ORDER BY b.title
            """, (f"%{q}%", f"%{q}%", f"%{q}%"))
        else:
            cur.execute("""
                SELECT b.id_book, b.title, a.full_name, b.price, b.stock_qty
                FROM Books b JOIN Authors a ON b.id_author = a.id_author
                WHERE b.stock_qty > 0 ORDER BY b.title
            """)
        for row in cur.fetchall():
            self.sale_tree.insert("", "end", values=row)
        conn.close()

    def on_sale_select(self, event):
        sel = self.sale_tree.selection()
        if not sel:
            return
        vals = self.sale_tree.item(sel[0])["values"]
        self.current_book_id = vals[0]
        self.current_book_price = float(vals[3])
        self.current_book_stock = int(vals[4])
        self.selected_book_lbl.config(text=f"{vals[1]}\n{vals[2]}\nЦена: {vals[3]} ₽")

    def make_sale(self):
        if not self.current_book_id:
            messagebox.showwarning("Внимание", "Выберите книгу")
            return
        try:
            qty = int(self.qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество должно быть положительным целым числом")
            return

        if qty > self.current_book_stock:
            messagebox.showerror("Ошибка", f"Недостаточно товара на складе (доступно: {self.current_book_stock})")
            return

        total = round(self.current_book_price * qty, 2)

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("BEGIN")
            cur.execute("INSERT INTO Sales (id_user, total_sum) VALUES (?, ?)", (self.user_id, total))
            sale_id = cur.lastrowid
            cur.execute("""
                INSERT INTO Sale_Items (id_sale, id_book, quantity, sale_price)
                VALUES (?, ?, ?, ?)
            """, (sale_id, self.current_book_id, qty, self.current_book_price))
            cur.execute("UPDATE Books SET stock_qty = stock_qty - ? WHERE id_book = ?", (qty, self.current_book_id))
            conn.commit()
            messagebox.showinfo("Успех", f"Продажа оформлена\nСумма: {total:.2f} ₽")
            self.load_sale_books()
            self.load_books()
            self.refresh_last_sales()
            self.current_book_id = None
            self.selected_book_lbl.config(text="—")
            self.qty_var.set("1")
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Ошибка", str(e))
        finally:
            conn.close()

    def refresh_last_sales(self):
        self.last_sales.config(state="normal")
        self.last_sales.delete("1.0", "end")
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id_sale, s.sale_date, s.total_sum, u.login
            FROM Sales s JOIN Users u ON s.id_user = u.id_user
            ORDER BY s.id_sale DESC LIMIT 15
        """)
        for row in cur.fetchall():
            self.last_sales.insert("end", f"#{row[0]} {row[1][:16]}\n{row[3]} — {row[2]:.2f} ₽\n\n")
        conn.close()
        self.last_sales.config(state="disabled")

    def build_refs_tab(self):
        notebook = ttk.Notebook(self.tab_refs)
        notebook.pack(fill="both", expand=True, padx=5, pady=5)

        self.ref_trees = {}
        for name, table, col in [("Авторы", "Authors", "full_name"),
                                  ("Издательства", "Publishers", "publisher_name"),
                                  ("Жанры", "Genres", "genre_name")]:
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=name)
            top = ttk.Frame(frame)
            top.pack(fill="x", pady=5)
            ttk.Button(top, text="Добавить", command=lambda t=table, c=col: self.add_ref(t, c)).pack(side="left", padx=3)
            ttk.Button(top, text="Удалить", command=lambda t=table: self.delete_ref(t)).pack(side="left", padx=3)

            tree = ttk.Treeview(frame, columns=("id", "name"), show="headings", height=18)
            tree.heading("id", text="ID")
            tree.heading("name", text="Наименование")
            tree.column("id", width=50)
            tree.column("name", width=400)
            tree.pack(fill="both", expand=True, padx=5, pady=5)
            self.ref_trees[table] = tree
            self.load_ref(table)

    def load_ref(self, table):
        tree = self.ref_trees[table]
        for i in tree.get_children():
            tree.delete(i)
        col = {"Authors": "full_name", "Publishers": "publisher_name", "Genres": "genre_name"}[table]
        pk = {"Authors": "id_author", "Publishers": "id_publisher", "Genres": "id_genre"}[table]
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(f"SELECT {pk}, {col} FROM {table} ORDER BY {col}")
        for row in cur.fetchall():
            tree.insert("", "end", values=row)
        conn.close()

    def add_ref(self, table, col):
        name = simpledialog.askstring("Добавление", "Введите наименование:")
        if not name or not name.strip():
            return
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(f"INSERT INTO {table} ({col}) VALUES (?)", (name.strip(),))
            conn.commit()
            self.load_ref(table)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            conn.close()

    def delete_ref(self, table):
        tree = self.ref_trees[table]
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите запись")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить запись?"):
            return
        pk_val = tree.item(sel[0])["values"][0]
        pk = {"Authors": "id_author", "Publishers": "id_publisher", "Genres": "id_genre"}[table]
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(f"DELETE FROM {table} WHERE {pk} = ?", (pk_val,))
            conn.commit()
            self.load_ref(table)
        except sqlite3.IntegrityError:
            messagebox.showerror("Ошибка", "Нельзя удалить — есть связанные книги")
        finally:
            conn.close()

    def build_reports_tab(self):
        top = ttk.Frame(self.tab_reports)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Label(top, text="Отчёт по выручке за период").pack(anchor="w")
        period = ttk.Frame(top)
        period.pack(anchor="w", pady=5)
        ttk.Label(period, text="С:").pack(side="left")
        self.date_from = ttk.Entry(period, width=12)
        self.date_from.insert(0, datetime.now().strftime("%Y-%m-01"))
        self.date_from.pack(side="left", padx=3)
        ttk.Label(period, text="По:").pack(side="left")
        self.date_to = ttk.Entry(period, width=12)
        self.date_to.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_to.pack(side="left", padx=3)
        ttk.Button(period, text="Сформировать", command=self.report_revenue).pack(side="left", padx=10)

        self.revenue_lbl = ttk.Label(top, text="", font=("Arial", 12, "bold"))
        self.revenue_lbl.pack(anchor="w", pady=5)

        ttk.Separator(self.tab_reports, orient="horizontal").pack(fill="x", padx=10, pady=10)

        ttk.Label(self.tab_reports, text="Книги с низким остатком (≤ 5 шт.)", font=("Arial", 10, "bold")).pack(anchor="w", padx=10)
        cols = ("id", "title", "author", "stock", "price")
        self.low_tree = ttk.Treeview(self.tab_reports, columns=cols, show="headings", height=12)
        for c, t in zip(cols, ["ID", "Название", "Автор", "Остаток", "Цена"]):
            self.low_tree.heading(c, text=t)
            self.low_tree.column(c, width=100 if c != "title" else 250)
        self.low_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.load_low_stock()

    def report_revenue(self):
        d_from = self.date_from.get().strip()
        d_to = self.date_to.get().strip()
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("""
                SELECT COALESCE(SUM(total_sum), 0), COUNT(*)
                FROM Sales
                WHERE date(sale_date) BETWEEN date(?) AND date(?)
            """, (d_from, d_to))
            total, cnt = cur.fetchone()
            self.revenue_lbl.config(text=f"Выручка за период: {total:.2f} ₽  |  Чеков: {cnt}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Некорректные даты\n{e}")
        finally:
            conn.close()

    def load_low_stock(self):
        for i in self.low_tree.get_children():
            self.low_tree.delete(i)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT b.id_book, b.title, a.full_name, b.stock_qty, b.price
            FROM Books b JOIN Authors a ON b.id_author = a.id_author
            WHERE b.stock_qty <= 5
            ORDER BY b.stock_qty
        """)
        for row in cur.fetchall():
            self.low_tree.insert("", "end", values=row)
        conn.close()

    def manage_users(self):
        win = tk.Toplevel(self.root)
        win.title("Управление пользователями")
        win.geometry("500x350")
        win.transient(self.root)
        win.grab_set()

        tree = ttk.Treeview(win, columns=("id", "login", "role"), show="headings", height=10)
        tree.heading("id", text="ID")
        tree.heading("login", text="Логин")
        tree.heading("role", text="Роль")
        tree.column("id", width=50)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        def refresh():
            for i in tree.get_children():
                tree.delete(i)
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("SELECT id_user, login, role FROM Users ORDER BY id_user")
            for row in cur.fetchall():
                tree.insert("", "end", values=row)
            conn.close()

        def add_user():
            login = simpledialog.askstring("Новый пользователь", "Логин:", parent=win)
            if not login:
                return
            password = simpledialog.askstring("Новый пользователь", "Пароль:", parent=win, show="*")
            if not password:
                return
            role = simpledialog.askstring("Новый пользователь", "Роль (Admin/Manager):", parent=win)
            if role not in ("Admin", "Manager"):
                messagebox.showerror("Ошибка", "Роль должна быть Admin или Manager")
                return
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("INSERT INTO Users (login, password_hash, role) VALUES (?, ?, ?)",
                            (login, hash_password(password), role))
                conn.commit()
                refresh()
            except sqlite3.IntegrityError:
                messagebox.showerror("Ошибка", "Логин уже существует")
            finally:
                conn.close()

        def delete_user():
            sel = tree.selection()
            if not sel:
                return
            uid = tree.item(sel[0])["values"][0]
            if uid == self.user_id:
                messagebox.showerror("Ошибка", "Нельзя удалить себя")
                return
            if messagebox.askyesno("Подтверждение", "Удалить пользователя?"):
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("DELETE FROM Users WHERE id_user = ?", (uid,))
                conn.commit()
                conn.close()
                refresh()

        btn_frame = ttk.Frame(win)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="Добавить", command=add_user).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Удалить", command=delete_user).pack(side="left", padx=5)
        refresh()


if __name__ == "__main__":
    init_db()
    MainApp()