import socket
import threading
import os
import base64
import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog
from datetime import datetime
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

PORT = 5555
clients = {}
SECRET_KEY = os.urandom(32)

# ================= ENCRYPTION =================
def encrypt_message(message):
    iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(message.encode()) + padder.finalize()
    cipher = Cipher(algorithms.AES(SECRET_KEY), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()
    return base64.b64encode(iv + ciphertext)

def decrypt_message(data):
    data = base64.b64decode(data)
    iv = data[:16]
    ciphertext = data[16:]
    cipher = Cipher(algorithms.AES(SECRET_KEY), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return (unpadder.update(padded) + unpadder.finalize()).decode()

# ================= SERVER =================
def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("0.0.0.0", PORT))
    server.listen()
    chat_area.insert(tk.END, "[SERVER STARTED]\n")

    def handle_client(conn):
        try:
            username = decrypt_message(conn.recv(4096))
            clients[conn] = username
            update_users()
            broadcast(f"[{username} joined the chat]")

            while True:
                msg = conn.recv(4096)
                if not msg:
                    break
                message = decrypt_message(msg)
                timestamp = datetime.now().strftime("%H:%M:%S")
                full_msg = f"{timestamp} | {message}"
                broadcast(full_msg)
                save_log(full_msg)
        except:
            pass
        finally:
            if conn in clients:
                left_user = clients[conn]
                del clients[conn]
                broadcast(f"[{left_user} left]")
                update_users()
            conn.close()

    def accept():
        while True:
            conn, addr = server.accept()
            threading.Thread(target=handle_client, args=(conn,), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()

def broadcast(message):
    chat_area.insert(tk.END, message + "\n")
    chat_area.yview(tk.END)
    for client in clients:
        try:
            client.send(encrypt_message(message))
        except:
            pass

def update_users():
    users_list.delete(0, tk.END)
    for user in clients.values():
        users_list.insert(tk.END, user)

def save_log(message):
    with open("chat_history.txt", "a") as f:
        f.write(message + "\n")

# ================= CLIENT =================
def connect_server():
    global client_socket
    try:
        ip = ip_entry.get()
        username = username_entry.get()
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((ip, PORT))
        client_socket.send(encrypt_message(username))
        chat_area.insert(tk.END, "[CONNECTED]\n")

        def receive():
            while True:
                try:
                    msg = client_socket.recv(4096)
                    chat_area.insert(tk.END, decrypt_message(msg) + "\n")
                    chat_area.yview(tk.END)
                except:
                    break

        threading.Thread(target=receive, daemon=True).start()
    except:
        messagebox.showerror("Error", "Connection Failed")

def send_message():
    message = f"{username_entry.get()}: {message_entry.get()}"
    if message_entry.get() == "":
        return
    try:
        client_socket.send(encrypt_message(message))
        message_entry.delete(0, tk.END)
    except:
        messagebox.showerror("Error", "Not connected")

def export_chat():
    file = filedialog.asksaveasfilename(defaultextension=".txt")
    if file:
        with open(file, "w") as f:
            f.write(chat_area.get("1.0", tk.END))

# ================= GUI =================
root = tk.Tk()
root.title("🔐 Secure Chat PRO")
root.geometry("900x600")
root.configure(bg="#121212")

title = tk.Label(root, text="Secure Encrypted Chat ", fg="cyan", bg="#121212", font=("Arial", 18, "bold"))
title.pack(pady=10)

top_frame = tk.Frame(root, bg="#121212")
top_frame.pack()

username_entry = tk.Entry(top_frame, width=15)
username_entry.insert(0, "Username")
username_entry.grid(row=0, column=0, padx=5)

ip_entry = tk.Entry(top_frame, width=15)
ip_entry.insert(0, "127.0.0.1")
ip_entry.grid(row=0, column=1, padx=5)

tk.Button(top_frame, text="Start Server", bg="green", fg="white", command=start_server).grid(row=0, column=2, padx=5)
tk.Button(top_frame, text="Connect", bg="blue", fg="white", command=connect_server).grid(row=0, column=3, padx=5)
tk.Button(top_frame, text="Export Chat", bg="orange", fg="black", command=export_chat).grid(row=0, column=4, padx=5)

main_frame = tk.Frame(root, bg="#121212")
main_frame.pack(pady=10)

chat_area = scrolledtext.ScrolledText(main_frame, width=70, height=25, bg="#1e1e1e", fg="white")
chat_area.grid(row=0, column=0, padx=10)

users_list = tk.Listbox(main_frame, width=20, bg="#1e1e1e", fg="cyan")
users_list.grid(row=0, column=1)

bottom_frame = tk.Frame(root, bg="#121212")
bottom_frame.pack()

message_entry = tk.Entry(bottom_frame, width=60)
message_entry.grid(row=0, column=0, padx=10)

tk.Button(bottom_frame, text="Send", bg="red", fg="white", command=send_message).grid(row=0, column=1)

root.mainloop()
