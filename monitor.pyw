#!/usr/bin/env python3
"""
DevMonitor Pro – Advanced System Monitor for Windows
Optimized for Advan Laptops with Modern UI
"""

import tkinter as tk
from tkinter import ttk, messagebox
import psutil
import platform
import time
import socket
import sys
import math
import subprocess
import re
import json
from collections import deque
import os
from datetime import datetime

# ========== KONFIGURASI WARNA (Modern Dark Theme) ==========
COLORS = {
    "bg": "#0d1117",
    "surface": "#161b22",
    "card": "#1a1f2e",
    "card_hover": "#1f2533",
    "border": "#2d3340",
    "text": "#e6edf3",
    "muted": "#8b949e",
    "cpu": "#58a6ff",
    "ram": "#3fb950",
    "disk": "#d29922",
    "net": "#bc8cff",
    "fan": "#f85149",
    "danger": "#f85149",
    "warn": "#d29922",
    "accent": "#58a6ff",
    "gradient1": "#58a6ff",
    "gradient2": "#3fb950",
    "battery": "#3fb950",
    "battery_low": "#f85149",
    "battery_charge": "#58a6ff",
}

# ========== FUNGSI PEMBANTU ==========
def fmt_bytes(n):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"

def uptime_str():
    try:
        s = int(time.time() - psutil.boot_time())
        d, s = divmod(s, 86400)
        h, s = divmod(s, 3600)
        m, s = divmod(s, 60)
        return (f"{d}d " if d else "") + f"{h:02d}:{m:02d}:{s:02d}"
    except:
        return "N/A"

def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "N/A"

def get_windows_fan_speed():
    """Mendapatkan kecepatan kipas di Windows menggunakan WMI"""
    try:
        import wmi
        w = wmi.WMI()
        
        # Coba dapatkan dari Win32_Fan
        fans = []
        try:
            for fan in w.Win32_Fan():
                if fan.DesiredSpeed and fan.DesiredSpeed > 0:
                    fans.append(int(fan.DesiredSpeed))
        except:
            pass
        
        # Coba dari Win32_Temperature atau sensor lain
        if not fans:
            try:
                # Beberapa laptop Advan menyimpan info fan di registry atau WMI khusus
                for sensor in w.Win32_PerfFormattedData_Counters_ThermalZoneInformation():
                    if hasattr(sensor, 'Temperature') and sensor.Temperature:
                        # Convert ke RPM (approximate)
                        temp = float(sensor.Temperature)
                        if temp > 30:  # Fan aktif jika suhu di atas 30°C
                            estimated_rpm = min(5000, int((temp - 30) * 150 + 1000))
                            fans.append(estimated_rpm)
            except:
                pass
        
        # Jika masih tidak ada, gunakan OpenHardwareMonitor atau LibreHardwareMonitor
        if not fans:
            try:
                # Coba baca dari WMI namespace OpenHardwareMonitor
                try:
                    wmi_ohm = wmi.WMI(namespace="root\\OpenHardwareMonitor")
                    for sensor in wmi_ohm.Sensor():
                        if sensor.SensorType == 'Fan' and 'Fan' in sensor.Name:
                            if sensor.Value and float(sensor.Value) > 0:
                                fans.append(int(float(sensor.Value)))
                except:
                    pass
            except:
                pass
        
        return fans if fans else [0]
        
    except ImportError:
        # Fallback: gunakan estimasi berdasarkan suhu CPU
        try:
            temps = get_cpu_temperature()
            if temps > 40:
                return [min(6000, int((temps - 30) * 200))]
            return [0]
        except:
            return [0]
    except Exception as e:
        # Silent fail dengan estimasi
        try:
            temps = get_cpu_temperature()
            if temps > 40:
                return [min(6000, int((temps - 30) * 200))]
            return [0]
        except:
            return [0]

def get_cpu_temperature():
    """Dapatkan suhu CPU di Windows"""
    try:
        import wmi
        w = wmi.WMI()
        
        # Coba dari MSAcpi_ThermalZoneTemperature
        try:
            for sensor in w.MSAcpi_ThermalZoneTemperature():
                if sensor.CurrentTemperature:
                    # Konversi dari Kelvin ke Celsius (10 * Kelvin)
                    temp = (float(sensor.CurrentTemperature) / 10) - 273.15
                    return temp
        except:
            pass
        
        # Coba dari Win32_TemperatureProbe
        try:
            for sensor in w.Win32_TemperatureProbe():
                if sensor.CurrentReading:
                    return float(sensor.CurrentReading)
        except:
            pass
        
        return 35.0  # Default fallback
        
    except:
        return 35.0

def get_battery_info():
    """Dapatkan informasi baterai laptop"""
    try:
        battery = psutil.sensors_battery()
        if battery:
            percent = battery.percent
            plugged = battery.power_plugged
            time_left = ""
            
            if not plugged and battery.secsleft != psutil.POWER_TIME_UNLIMITED:
                hours, remainder = divmod(battery.secsleft, 3600)
                minutes, _ = divmod(remainder, 60)
                time_left = f"{hours}h {minutes}m remaining"
            
            return {
                "percent": percent,
                "plugged": plugged,
                "time_left": time_left
            }
    except:
        pass
    return {"percent": 0, "plugged": False, "time_left": ""}

# ========== CIRCULAR PROGRESS BAR ==========
class CircularProgress(tk.Canvas):
    def __init__(self, parent, size=100, color="#58a6ff", **kwargs):
        super().__init__(parent, width=size, height=size, 
                        bg=COLORS["card"], highlightthickness=0, **kwargs)
        self.size = size
        self.color = color
        self.value = 0
        self.target_value = 0
        
        # Background circle
        self.create_arc(8, 8, size-8, size-8, 
                       start=0, extent=359.9,
                       outline=COLORS["border"], 
                       width=8, style="arc")
        
        # Background track (glow effect)
        self.track = self.create_arc(8, 8, size-8, size-8,
                                    start=90, extent=359.9,
                                    outline=color,
                                    width=8, style="arc",
                                    stipple="gray25")
        
        # Progress arc
        self.progress = self.create_arc(8, 8, size-8, size-8,
                                       start=90, extent=0,
                                       outline=color,
                                       width=8, style="arc")
        
        # Inner circle for glass effect
        self.inner = self.create_oval(size//2-30, size//2-30, 
                                      size//2+30, size//2+30,
                                      fill=COLORS["surface"], 
                                      outline="")
        
        # Percentage text
        self.text = self.create_text(size//2, size//2-5,
                                    text="0%", fill=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"))
        
        # Subtitle text
        self.subtitle = self.create_text(size//2, size//2+15,
                                        text="", fill=COLORS["muted"],
                                        font=("Segoe UI", 7))
    
    def set_value(self, value, subtitle=""):
        self.target_value = min(100, max(0, value))
        if subtitle:
            self.itemconfig(self.subtitle, text=subtitle)
        self.animate()
    
    def animate(self):
        # Smooth animation
        self.value += (self.target_value - self.value) * 0.2
        
        extent = (self.value / 100) * 359.9
        self.itemconfig(self.progress, extent=extent)
        
        # Dynamic color based on value
        if self.value > 90:
            color = COLORS["danger"]
        elif self.value > 70:
            color = COLORS["warn"]
        else:
            color = self.color
        
        self.itemconfig(self.progress, outline=color)
        self.itemconfig(self.track, outline=color)
        self.itemconfig(self.text, text=f"{self.value:.0f}%")
        
        if abs(self.value - self.target_value) > 0.1:
            self.after(30, self.animate)

# ========== MINI GRAPH WIDGET ==========
class MiniGraph(tk.Canvas):
    def __init__(self, parent, width=200, height=60, color="#58a6ff", **kwargs):
        super().__init__(parent, width=width, height=height,
                        bg=COLORS["card"], highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        self.color = color
        self.data = deque(maxlen=60)
        
        # Grid lines
        for i in range(1, 4):
            y = (height / 4) * i
            self.create_line(0, y, width, y, fill=COLORS["border"], dash=(2, 4))
    
    def add_data(self, value):
        self.data.append(value)
        self.draw_graph()
    
    def draw_graph(self):
        self.delete("graph")
        if len(self.data) < 2:
            return
        
        # Draw filled area graph
        points = []
        for i, value in enumerate(self.data):
            x = (i / (len(self.data) - 1)) * self.width if len(self.data) > 1 else 0
            y = self.height - (value / 100) * (self.height - 4)
            points.extend([x, y])
        
        # Create gradient effect
        for i in range(len(points)-3, -1, -4):
            if i + 5 < len(points):
                self.create_line(points[i], points[i+1], 
                               points[i+4], points[i+5],
                               fill=self.color, width=2, tags="graph")

# ========== GLASS CARD WIDGET ==========
class GlassCard(tk.Frame):
    def __init__(self, parent, title, color, **kwargs):
        super().__init__(parent, bg=COLORS["card"], **kwargs)
        self.configure(highlightbackground=COLORS["border"], 
                      highlightthickness=1, cursor="hand2")
        
        # Hover effect
        self.bind("<Enter>", self.on_hover)
        self.bind("<Leave>", self.on_leave)
        
        # Header
        header = tk.Frame(self, bg=COLORS["card"])
        header.pack(fill="x", padx=12, pady=(8, 4))
        
        # Icon
        icon = tk.Label(header, text="▸", font=("Segoe UI", 10, "bold"),
                       fg=color, bg=COLORS["card"])
        icon.pack(side="left", padx=(0, 8))
        
        # Title
        tk.Label(header, text=title, font=("Segoe UI", 10, "bold"),
                fg=COLORS["muted"], bg=COLORS["card"]).pack(side="left")
        
        # Value frame
        value_frame = tk.Frame(self, bg=COLORS["card"])
        value_frame.pack(fill="x", padx=12, pady=(0, 4))
        
        self.value_label = tk.Label(value_frame, text="0", 
                                   font=("Segoe UI", 22, "bold"),
                                   fg=color, bg=COLORS["card"])
        self.value_label.pack(side="left")
        
        self.unit_label = tk.Label(value_frame, text="", 
                                  font=("Segoe UI", 9),
                                  fg=COLORS["muted"], bg=COLORS["card"])
        self.unit_label.pack(side="left", padx=(5, 0))
        
        # Detail
        self.detail_label = tk.Label(self, text="", 
                                    font=("Segoe UI", 8),
                                    fg=COLORS["muted"], bg=COLORS["card"])
        self.detail_label.pack(fill="x", padx=12, pady=(0, 8))
    
    def on_hover(self, event):
        self.configure(highlightbackground=COLORS["accent"])
    
    def on_leave(self, event):
        self.configure(highlightbackground=COLORS["border"])
    
    def set_value(self, value, unit="", detail=""):
        self.value_label.config(text=str(value))
        if unit:
            self.unit_label.config(text=unit)
        if detail:
            self.detail_label.config(text=detail)

# ========== APLIKASI UTAMA ==========
class DevMonitorPro:
    WIDTH, HEIGHT = 520, 780

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("DevMonitor Pro - Windows Edition")
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(True, True)
        self.root.minsize(480, 700)
        
        # Set icon (optional)
        try:
            self.root.iconbitmap(default="monitor.ico")
        except:
            pass
        
        # Historical data
        self.cpu_history = deque(maxlen=60)
        self.ram_history = deque(maxlen=60)
        
        # Network & Disk data
        self.net_prev = psutil.net_io_counters()
        self.disk_prev = psutil.disk_io_counters()
        self.time_prev = time.time()
        
        # Fan & Battery
        self.fan_speeds = [0]
        self.battery_info = {}
        
        # Update counter
        self.update_count = 0
        
        self.build_ui()
        self.update_loop()
        
        # Center window
        self.center_window()
        
        self.root.mainloop()

    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def build_ui(self):
        # ===== HEADER =====
        header = tk.Frame(self.root, bg=COLORS["surface"], height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        # Logo and Title
        title_frame = tk.Frame(header, bg=COLORS["surface"])
        title_frame.pack(side="left", padx=20, pady=10)
        
        tk.Label(title_frame, text="◆", font=("Segoe UI", 16),
                fg=COLORS["accent"], bg=COLORS["surface"]).pack(side="left")
        tk.Label(title_frame, text="DevMonitor", font=("Segoe UI", 14, "bold"),
                fg=COLORS["text"], bg=COLORS["surface"]).pack(side="left", padx=8)
        tk.Label(title_frame, text="PRO", font=("Segoe UI", 10, "bold"),
                fg=COLORS["accent"], bg=COLORS["surface"]).pack(side="left")
        
        # Clock & Date
        clock_frame = tk.Frame(header, bg=COLORS["surface"])
        clock_frame.pack(side="right", padx=20, pady=10)
        
        self.clock_var = tk.StringVar()
        self.date_var = tk.StringVar()
        
        tk.Label(clock_frame, textvariable=self.clock_var, 
                font=("Consolas", 14, "bold"),
                fg=COLORS["accent"], bg=COLORS["surface"]).pack(anchor="e")
        tk.Label(clock_frame, textvariable=self.date_var, 
                font=("Segoe UI", 8),
                fg=COLORS["muted"], bg=COLORS["surface"]).pack(anchor="e")
        
        # ===== MAIN CONTAINER =====
        container = tk.Frame(self.root, bg=COLORS["bg"])
        container.pack(fill="both", expand=True)
        
        # Canvas untuk scroll
        self.canvas = tk.Canvas(container, bg=COLORS["bg"], highlightthickness=0)
        self.scrollable_frame = tk.Frame(self.canvas, bg=COLORS["bg"])
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw",
                                width=self.WIDTH - 10)
        
        self.canvas.pack(side="left", fill="both", expand=True, padx=5)
        
        # Bind mouse scroll
        self.bind_mousewheel()
        
        # ===== PERFORMANCE SECTION =====
        perf_label = tk.Label(self.scrollable_frame, text="PERFORMANCE", 
                             font=("Segoe UI", 9, "bold"),
                             fg=COLORS["muted"], bg=COLORS["bg"])
        perf_label.pack(anchor="w", padx=20, pady=(15, 5))
        
        # CPU & RAM Progress
        progress_frame = tk.Frame(self.scrollable_frame, bg=COLORS["bg"])
        progress_frame.pack(fill="x", padx=20, pady=10)
        
        # CPU Circle
        cpu_frame = tk.Frame(progress_frame, bg=COLORS["card"], padx=15, pady=15)
        cpu_frame.pack(side="left", padx=5)
        self.cpu_progress = CircularProgress(cpu_frame, 130, COLORS["cpu"])
        self.cpu_progress.pack()
        
        # RAM Circle
        ram_frame = tk.Frame(progress_frame, bg=COLORS["card"], padx=15, pady=15)
        ram_frame.pack(side="left", padx=5)
        self.ram_progress = CircularProgress(ram_frame, 130, COLORS["ram"])
        self.ram_progress.pack()
        
        # ===== STATS CARDS =====
        stats_label = tk.Label(self.scrollable_frame, text="SYSTEM RESOURCES", 
                              font=("Segoe UI", 9, "bold"),
                              fg=COLORS["muted"], bg=COLORS["bg"])
        stats_label.pack(anchor="w", padx=20, pady=(15, 5))
        
        # Row 1: Disk & Network
        row1 = tk.Frame(self.scrollable_frame, bg=COLORS["bg"])
        row1.pack(fill="x", padx=20, pady=5)
        
        self.disk_card = GlassCard(row1, "Disk Activity", COLORS["disk"])
        self.disk_card.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        self.net_card = GlassCard(row1, "Network Speed", COLORS["net"])
        self.net_card.pack(side="left", fill="both", expand=True, padx=(5, 0))
        
        # Row 2: Fan & Battery
        row2 = tk.Frame(self.scrollable_frame, bg=COLORS["bg"])
        row2.pack(fill="x", padx=20, pady=5)
        
        self.fan_card = GlassCard(row2, "Fan Speed", COLORS["fan"])
        self.fan_card.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        self.battery_card = GlassCard(row2, "Battery", COLORS["battery"])
        self.battery_card.pack(side="left", fill="both", expand=True, padx=(5, 0))
        
        # ===== MINI GRAPHS =====
        graphs_label = tk.Label(self.scrollable_frame, text="REAL-TIME GRAPHS", 
                               font=("Segoe UI", 9, "bold"),
                               fg=COLORS["muted"], bg=COLORS["bg"])
        graphs_label.pack(anchor="w", padx=20, pady=(15, 5))
        
        graphs_frame = tk.Frame(self.scrollable_frame, bg=COLORS["bg"])
        graphs_frame.pack(fill="x", padx=20, pady=5)
        
        self.cpu_graph = MiniGraph(graphs_frame, 220, 80, COLORS["cpu"])
        self.cpu_graph.pack(side="left", padx=(0, 5), pady=10)
        
        self.ram_graph = MiniGraph(graphs_frame, 220, 80, COLORS["ram"])
        self.ram_graph.pack(side="left", padx=(5, 0), pady=10)
        
        # ===== SYSTEM INFORMATION =====
        sys_label = tk.Label(self.scrollable_frame, text="SYSTEM INFORMATION", 
                            font=("Segoe UI", 9, "bold"),
                            fg=COLORS["muted"], bg=COLORS["bg"])
        sys_label.pack(anchor="w", padx=20, pady=(15, 5))
        
        sys_frame = tk.Frame(self.scrollable_frame, bg=COLORS["card"], 
                            highlightbackground=COLORS["border"], highlightthickness=1)
        sys_frame.pack(fill="x", padx=20, pady=5)
        
        self.sys_vars = {}
        sys_info = [
            ("Hostname", "▸"),
            ("OS", "▸"),
            ("CPU Model", "▸"),
            ("RAM Total", "▸"),
            ("Uptime", "▸"),
            ("Local IP", "▸"),
        ]
        
        for label, icon in sys_info:
            row = tk.Frame(sys_frame, bg=COLORS["card"])
            row.pack(fill="x", padx=15, pady=4)
            
            tk.Label(row, text=icon, font=("Segoe UI", 8),
                    fg=COLORS["accent"], bg=COLORS["card"]).pack(side="left", padx=(0, 8))
            tk.Label(row, text=f"{label}:", width=12, anchor="w",
                    font=("Consolas", 9, "bold"), fg=COLORS["muted"],
                    bg=COLORS["card"]).pack(side="left")
            
            var = tk.StringVar(value="Loading...")
            tk.Label(row, textvariable=var, font=("Consolas", 9),
                    fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=5)
            self.sys_vars[label] = var
        
        # ===== TOP PROCESSES =====
        proc_label = tk.Label(self.scrollable_frame, text="TOP PROCESSES", 
                             font=("Segoe UI", 9, "bold"),
                             fg=COLORS["muted"], bg=COLORS["bg"])
        proc_label.pack(anchor="w", padx=20, pady=(15, 5))
        
        proc_frame = tk.Frame(self.scrollable_frame, bg=COLORS["card"],
                             highlightbackground=COLORS["border"], highlightthickness=1)
        proc_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        # Process Treeview
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                       background=COLORS["surface"],
                       foreground=COLORS["text"],
                       fieldbackground=COLORS["surface"],
                       borderwidth=0,
                       rowheight=25)
        style.configure("Treeview.Heading",
                       background=COLORS["card"],
                       foreground=COLORS["accent"],
                       font=("Segoe UI", 9, "bold"),
                       borderwidth=0)
        style.map("Treeview",
                 background=[("selected", COLORS["border"])],
                 foreground=[("selected", COLORS["text"])])
        
        self.proc_tree = ttk.Treeview(proc_frame, columns=("PID", "Name", "CPU", "RAM"),
                                     show="headings", height=8)
        self.proc_tree.heading("PID", text="PID")
        self.proc_tree.heading("Name", text="Process Name")
        self.proc_tree.heading("CPU", text="CPU %")
        self.proc_tree.heading("RAM", text="Memory")
        
        self.proc_tree.column("PID", width=60, anchor="center")
        self.proc_tree.column("Name", width=180)
        self.proc_tree.column("CPU", width=70, anchor="center")
        self.proc_tree.column("RAM", width=80, anchor="center")
        
        self.proc_tree.pack(fill="both", expand=True, padx=10, pady=(10, 5))
        
        # Control buttons
        btn_frame = tk.Frame(proc_frame, bg=COLORS["card"])
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        tk.Button(btn_frame, text="↻ Refresh", command=self.update_process_list,
                 bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 8), relief="flat",
                 cursor="hand2", padx=10).pack(side="left")
        
        tk.Button(btn_frame, text="✕ End Task", command=self.kill_process,
                 bg=COLORS["danger"], fg="white",
                 font=("Segoe UI", 8, "bold"), relief="flat",
                 cursor="hand2", padx=10).pack(side="right")
        
        # ===== FOOTER =====
        footer = tk.Frame(self.scrollable_frame, bg=COLORS["surface"], height=35)
        footer.pack(fill="x", pady=(15, 0))
        footer.pack_propagate(False)
        
        tk.Label(footer, text=f"DevMonitor Pro v2.1 | Windows {platform.release()}",
                font=("Consolas", 8), fg=COLORS["muted"],
                bg=COLORS["surface"]).pack(pady=8)
        
        # ===== TOMBOL THEME TOGGLE (Optional) =====
        self.theme_btn = tk.Button(self.root, text="🌙", command=self.toggle_theme,
                                  bg=COLORS["surface"], fg=COLORS["text"],
                                  font=("Segoe UI", 12), relief="flat",
                                  cursor="hand2")
        self.theme_btn.place(x=self.WIDTH-50, y=75)
    
    def bind_mousewheel(self):
        """Bind mouse wheel scrolling"""
        def on_mousewheel(event):
            if event.delta:
                self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_enter(event):
            self.canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        def on_leave(event):
            self.canvas.unbind_all("<MouseWheel>")
        
        self.canvas.bind("<Enter>", on_enter)
        self.canvas.bind("<Leave>", on_leave)
    
    def toggle_theme(self):
        """Toggle between dark and light theme (future implementation)"""
        pass
    
    def kill_process(self):
        """Kill selected process"""
        selection = self.proc_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", 
                                 "Please select a process from the list first")
            return
        
        item = self.proc_tree.item(selection[0])
        pid = int(item['values'][0])
        name = item['values'][1]
        
        result = messagebox.askyesno(
            "End Task",
            f"Are you sure you want to end '{name}' (PID: {pid})?\n\n"
            "Unsaved data may be lost.",
            icon="warning"
        )
        
        if result:
            try:
                proc = psutil.Process(pid)
                proc.terminate()
                proc.wait(timeout=3)
                messagebox.showinfo("Success", f"Process {name} ended successfully")
                self.update_process_list()
            except psutil.NoSuchProcess:
                messagebox.showerror("Error", "Process no longer exists")
            except psutil.AccessDenied:
                messagebox.showerror("Error", 
                                   "Access Denied. Try running as Administrator")
            except psutil.TimeoutExpired:
                try:
                    proc.kill()
                    messagebox.showinfo("Force Kill", 
                                      f"Process {name} was force-killed")
                except:
                    messagebox.showerror("Error", "Failed to kill process")
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {str(e)}")
    
    def update_loop(self):
        """Main update loop"""
        self.update_count += 1
        
        # Update UI components at different rates
        self.update_clock()  # Every second
        
        if self.update_count % 1 == 0:
            self.update_stats()
        
        if self.update_count % 2 == 0:
            self.update_fan_speed()
            self.update_battery()
        
        if self.update_count % 3 == 0:
            self.update_process_list()
        
        if self.update_count % 5 == 0:
            self.update_system_info()
        
        if self.update_count >= 3600:
            self.update_count = 0
        
        self.root.after(1000, self.update_loop)
    
    def update_clock(self):
        """Update clock and date"""
        now = datetime.now()
        self.clock_var.set(now.strftime("%H:%M:%S"))
        self.date_var.set(now.strftime("%A, %d %B %Y"))
    
    def update_stats(self):
        """Update all performance stats"""
        now = time.time()
        dt = max(now - self.time_prev, 0.001)
        self.time_prev = now
        
        # CPU
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_freq = psutil.cpu_freq()
        freq_text = f"{cpu_freq.current:.0f} MHz" if cpu_freq else ""
        self.cpu_progress.set_value(cpu_percent, freq_text)
        self.cpu_history.append(cpu_percent)
        self.cpu_graph.add_data(cpu_percent)
        
        # RAM
        ram = psutil.virtual_memory()
        ram_percent = ram.percent
        ram_used = fmt_bytes(ram.used)
        ram_total = fmt_bytes(ram.total)
        self.ram_progress.set_value(ram_percent, ram_used)
        self.ram_history.append(ram_percent)
        self.ram_graph.add_data(ram_percent)
        
        # Disk I/O
        try:
            dio = psutil.disk_io_counters()
            read_speed = (dio.read_bytes - self.disk_prev.read_bytes) / dt
            write_speed = (dio.write_bytes - self.disk_prev.write_bytes) / dt
            total_speed = (read_speed + write_speed) / (1024 * 1024)
            
            if total_speed > 1:
                self.disk_card.set_value(f"{total_speed:.1f}", "MB/s",
                                        f"Read: {read_speed/(1024*1024):.1f} • Write: {write_speed/(1024*1024):.1f}")
            else:
                self.disk_card.set_value(f"{total_speed*1024:.0f}", "KB/s",
                                        "Low activity")
            self.disk_prev = dio
        except:
            self.disk_card.set_value("N/A", "", "Disk info unavailable")
        
        # Network I/O
        try:
            nio = psutil.net_io_counters()
            sent_speed = (nio.bytes_sent - self.net_prev.bytes_sent) / dt
            recv_speed = (nio.bytes_recv - self.net_prev.bytes_recv) / dt
            total_net = (sent_speed + recv_speed) / 1024
            
            if total_net > 1024:
                self.net_card.set_value(f"{total_net/1024:.1f}", "MB/s",
                                       f"↓ {recv_speed/(1024*1024):.1f} MB/s • ↑ {sent_speed/(1024*1024):.1f} MB/s")
            else:
                self.net_card.set_value(f"{total_net:.0f}", "KB/s",
                                       f"↓ {recv_speed/1024:.0f} KB/s • ↑ {sent_speed/1024:.0f} KB/s")
            self.net_prev = nio
        except:
            self.net_card.set_value("N/A", "", "Network info unavailable")
    
    def update_fan_speed(self):
        """Update fan speed"""
        if self.update_count % 5 == 0:  # Check every 5 seconds
            self.fan_speeds = get_windows_fan_speed()
        
        if self.fan_speeds and len(self.fan_speeds) > 0:
            avg_speed = sum(self.fan_speeds) / len(self.fan_speeds)
            if avg_speed > 0:
                # Get CPU temp for context
                cpu_temp = get_cpu_temperature()
                self.fan_card.set_value(f"{avg_speed:.0f}", "RPM",
                                       f"CPU Temp: {cpu_temp:.1f}°C")
            else:
                self.fan_card.set_value("0", "RPM", "Fan is idle")
        else:
            self.fan_card.set_value("N/A", "", "Fan data unavailable")
    
    def update_battery(self):
        """Update battery information"""
        battery = get_battery_info()
        
        if battery["percent"] > 0:
            percent = battery["percent"]
            plugged = battery["plugged"]
            time_left = battery["time_left"]
            
            # Color coding for battery
            if plugged:
                status = "Charging"
                color = COLORS["battery_charge"]
            elif percent <= 20:
                status = "Low Battery"
                color = COLORS["battery_low"]
            else:
                status = "On Battery"
                color = COLORS["battery"]
            
            self.battery_card.set_value(f"{percent}%", status,
                                       time_left if time_left else "")
            self.battery_card.value_label.config(fg=color)
        else:
            self.battery_card.set_value("N/A", "", "No battery detected")
    
    def update_system_info(self):
        """Update system information"""
        info = {
            "Hostname": socket.gethostname(),
            "OS": f"Windows {platform.release()}",
            "CPU Model": platform.processor() or psutil.cpu_count(logical=False),
            "RAM Total": fmt_bytes(psutil.virtual_memory().total),
            "Uptime": uptime_str(),
            "Local IP": local_ip(),
        }
        
        for key, var in self.sys_vars.items():
            var.set(str(info.get(key, "N/A")))
    
    def update_process_list(self):
        """Update top processes list"""
        # Clear existing items
        for item in self.proc_tree.get_children():
            self.proc_tree.delete(item)
        
        # Get processes sorted by CPU
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                pinfo = proc.info
                processes.append(pinfo)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        processes.sort(key=lambda p: p.get('cpu_percent', 0) or 0, reverse=True)
        
        # Add top 15
        for p in processes[:15]:
            if p['cpu_percent'] is not None and p['cpu_percent'] > 0.1:
                self.proc_tree.insert("", "end", values=(
                    p['pid'],
                    p.get('name', 'Unknown')[:30],
                    f"{p['cpu_percent']:.1f}",
                    f"{p.get('memory_percent', 0):.1f}%"
                ))

if __name__ == "__main__":
    # Check for required modules
    required_modules = ['psutil']
    missing = []
    
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    if missing:
        print("Installing required modules...")
        for module in missing:
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", module])
                print(f"✓ {module} installed")
            except:
                print(f"✗ Failed to install {module}")
                print("Please run: pip install psutil")
                sys.exit(1)
    
    # Optional WMI installation for better Windows integration
    try:
        import wmi
    except ImportError:
        print("\nTip: Install WMI for better hardware monitoring:")
        print("pip install wmi")
        print("Continuing with basic monitoring...\n")
    
    print("Starting DevMonitor Pro...")
    app = DevMonitorPro()