import flet as ft
import sqlite3
from datetime import datetime, date, timedelta

def init_db():
    conn = sqlite3.connect("vadi_gross.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    exp_date TEXT NOT NULL,
                    qty INTEGER DEFAULT 1,
                    added_date TEXT)''')
    conn.commit()
    conn.close()

def get_all_products():
    conn = sqlite3.connect("vadi_gross.db")
    c = conn.cursor()
    c.execute("SELECT * FROM products ORDER BY exp_date ASC")
    return c.fetchall()

def add_product(name, exp_date, qty):
    conn = sqlite3.connect("vadi_gross.db")
    c = conn.cursor()
    c.execute("INSERT INTO products (name, exp_date, qty, added_date) VALUES (?, ?, ?, ?)",
              (name, exp_date, qty, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def delete_product(pid):
    conn = sqlite3.connect("vadi_gross.db")
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id = ?", (pid,))
    conn.commit()
    conn.close()

def main(page: ft.Page):
    page.title = "Vadi Gross - Son Kullanma Takip"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 10
    page.scroll = ft.ScrollMode.AUTO
    init_db()

    def show_snackbar(message, color="green"):
        snack = ft.SnackBar(content=ft.Text(message, color="white"), bgcolor=color, duration=5000)
        page.overlay.append(snack)
        snack.open = True
        page.update()

    def calculate_days_left(exp_date_str):
        try:
            exp_date = datetime.strptime(exp_date_str, "%Y-%m-%d").date()
            return (exp_date - date.today()).days
        except:
            return 999

    def get_color(days):
        if days < 0: return "red"
        elif days == 0: return "orange"
        elif days <= 7: return "amber"
        elif days <= 30: return "blue"
        else: return "green"

    def delete_clicked(e, pid):
        delete_product(pid)
        show_snackbar("🗑️ Ürün silindi!", "red")
        refresh_list()

    def check_notifications(e=None):
        products = get_all_products()
        expired = sum(1 for p in products if calculate_days_left(p[2]) < 0)
        expiring = sum(1 for p in products if 0 <= calculate_days_left(p[2]) <= 7)
        min_days = min([calculate_days_left(p[2]) for p in products if 0 <= calculate_days_left(p[2]) <= 7] or [0])
        
        if expired or expiring:
            msg = f"⚠️ {expired} ürün süresi dolmuş!"
            if expiring:
                msg += f"\n{expiring} ürün {min_days} gün içinde bitecek!"
            show_snackbar(msg, "red" if expired else "orange")
        else:
            show_snackbar("✅ Kritik ürün yok", "green")

    def refresh_list(e=None):
        products = get_all_products()
        product_list.controls.clear()
        search = search_field.value.lower().strip() if search_field.value else ""

        for p in products:
            pid, name, exp_date, qty, _ = p
            if search and search not in name.lower():
                continue
            days = calculate_days_left(exp_date)
            color = get_color(days)
            text = "Süresi Doldu!" if days < 0 else f"{days} gün kaldı"

            product_list.controls.append(
                ft.Card(
                    content=ft.Container(
                        content=ft.ListTile(
                            leading=ft.Text("📦", size=40, color=color),
                            title=ft.Text(name, weight=ft.FontWeight.BOLD),
                            subtitle=ft.Text(f"Skt: {exp_date} • {qty} adet"),
                            trailing=ft.ElevatedButton("🗑️", bgcolor="red", color="white", width=50,
                                on_click=lambda e, pid=pid: delete_clicked(e, pid))
                        ),
                        padding=10
                    ),
                    bgcolor="white",
                    elevation=2
                )
            )
        page.update()

    def add_new_product(e):
        if not name_field.value.strip() or not exp_date_picker.value:
            show_snackbar("Ürün adı ve SKT giriniz!", "red")
            return

        # ← TARİH DÜZELTME (1 GÜN KAYMASI İÇİN)
        dt = exp_date_picker.value
        if isinstance(dt, datetime):
            dt = dt + timedelta(days=1)   # Flet timezone hatasını telafi ediyoruz
        skt = dt.strftime("%Y-%m-%d")

        qty = int(qty_field.value or 1)
        add_product(name_field.value.strip(), skt, qty)

        show_snackbar("✅ Ürün eklendi!", "green")
        name_field.value = ""
        qty_field.value = "1"
        exp_date_picker.value = None
        date_button.text = "📅 SKT Seç (Takvim)"
        refresh_list()

    # Arayüz
    name_field = ft.TextField(label="Ürün Adı", expand=True)
    qty_field = ft.TextField(label="Adet", value="1", width=100, keyboard_type=ft.KeyboardType.NUMBER)

    exp_date_picker = ft.DatePicker(first_date=datetime(2025,1,1), last_date=datetime(2035,12,31))
    page.overlay.append(exp_date_picker)

    def open_date(e):
        exp_date_picker.open = True
        page.update()

    date_button = ft.ElevatedButton("📅 SKT Seç (Takvim)", on_click=open_date, expand=True)

    def date_changed(e):
        if exp_date_picker.value:
            dt = exp_date_picker.value
            if isinstance(dt, datetime):
                dt = dt + timedelta(days=1)
            date_button.text = f"📅 SKT: {dt.strftime('%Y-%m-%d')}"
            page.update()

    exp_date_picker.on_change = date_changed

    product_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)
    search_field = ft.TextField(label="Ürün ara...", on_change=refresh_list, expand=True)

    add_card = ft.Card(
        content=ft.Container(
            ft.Column([
                ft.Row([name_field, qty_field]),
                date_button,
                ft.ElevatedButton("➕ ÜRÜN EKLE", expand=True, on_click=add_new_product, bgcolor="blue", color="white")
            ], spacing=10),
            padding=15
        )
    )

    page.add(
        ft.AppBar(title=ft.Text("Vadi Gross Takip"), bgcolor="blue", color="white"),
        ft.Row([search_field]),
        add_card,
        ft.ElevatedButton("🛎️ Bildirimleri Test Et", on_click=check_notifications, bgcolor="orange", color="white", expand=True),
        ft.Divider(),
        ft.Text("Ürün Listesi", size=20, weight=ft.FontWeight.BOLD),
        product_list
    )

    refresh_list()
    check_notifications()

ft.app(target=main)