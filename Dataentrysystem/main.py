import tkinter as tk
from tkinter import messagebox, filedialog
import data_handler as dh

records = []

def refresh_table():
    listbox.delete(0, tk.END)
    for rec in records:
        listbox.insert(tk.END, f"{rec['ID']} - {rec['Name']} - {rec['Email']}")

def add_record():
    record = {
        "ID": id_entry.get(),
        "Name": name_entry.get(),
        "Email": email_entry.get()
    }
    if not record["ID"] or not record["Name"] or not record["Email"]:
        messagebox.showwarning("Warning", "All fields are required!")
        return
    records.append(record)
    refresh_table()
    id_entry.delete(0, tk.END)
    name_entry.delete(0, tk.END)
    email_entry.delete(0, tk.END)

def save_json():
    if not records:
        messagebox.showwarning("Warning", "No data to save!")
        return
    file_path = filedialog.asksaveasfilename(defaultextension=".json",
                                             filetypes=[("JSON files","*.json")])
    if file_path:
        dh.save_json(file_path, records)
        messagebox.showinfo("Saved", f"Data saved to {file_path}")

def save_csv():
    if not records:
        messagebox.showwarning("Warning", "No data to save!")
        return
    file_path = filedialog.asksaveasfilename(defaultextension=".csv",
                                             filetypes=[("CSV files","*.csv")])
    if file_path:
        fieldnames = ["ID", "Name", "Email"]
        dh.save_csv(file_path, records, fieldnames)
        messagebox.showinfo("Saved", f"Data saved to {file_path}")

root = tk.Tk()
root.title("Data Entry System")

tk.Label(root, text="ID").grid(row=0, column=0)
tk.Label(root, text="Name").grid(row=1, column=0)
tk.Label(root, text="Email").grid(row=2, column=0)

id_entry = tk.Entry(root)
name_entry = tk.Entry(root)
email_entry = tk.Entry(root)
id_entry.grid(row=0, column=1)
name_entry.grid(row=1, column=1)
email_entry.grid(row=2, column=1)

tk.Button(root, text="Add", command=add_record).grid(row=3, column=0)
tk.Button(root, text="Save JSON", command=save_json).grid(row=3, column=1)
tk.Button(root, text="Save CSV", command=save_csv).grid(row=3, column=2)

listbox = tk.Listbox(root, width=50)
listbox.grid(row=4, column=0, columnspan=3)

root.mainloop()
