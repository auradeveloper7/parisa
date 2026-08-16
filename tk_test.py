#!/usr/bin/env python3
import tkinter as tk

root = tk.Tk()
root.title("Tk Test")
root.geometry("600x400")
root.configure(bg="#cfe8ff")

frame = tk.Frame(root, bg="#cfe8ff")
frame.pack(expand=True, fill="both")

label = tk.Label(
    frame,
    text="TKINTER TEST WORKS",
    bg="#ffcc00",
    fg="#000000",
    font=("Arial", 22, "bold"),
)
label.pack(pady=30)

entry = tk.Entry(frame, width=30, bg="#ffffff", fg="#000000", font=("Arial", 14))
entry.pack(pady=10)

button = tk.Button(
    frame,
    text="TEST BUTTON",
    bg="#4caf50",
    fg="#ffffff",
    font=("Arial", 14, "bold"),
    width=16,
    height=2,
)
button.pack(pady=10)

root.update_idletasks()
print("TK_TEST_UI_CREATED", flush=True)
root.mainloop()
