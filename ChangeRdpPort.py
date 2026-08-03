# -*- coding: utf-8 -*-
"""
Windows 远程桌面端口号修改工具
功能：读取/修改 RDP 端口、更新防火墙规则、提示重启
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox
import winreg
import ctypes
import subprocess


def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def run_as_admin():
    """以管理员权限重新启动自身"""
    if not is_admin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable,
            f'"{__file__}"', None, 1
        )
        sys.exit(0)


# ---------------------------------------------------------------------------
# 注册表操作
# ---------------------------------------------------------------------------

REG_KEY_PATH = r"SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp"
REG_VALUE_NAME = "PortNumber"


def read_rdp_port():
    """从注册表读取当前 RDP 端口号，失败返回 None"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, REG_KEY_PATH, 0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        )
        value, reg_type = winreg.QueryValueEx(key, REG_VALUE_NAME)
        winreg.CloseKey(key)
        return int(value)
    except FileNotFoundError:
        return None
    except Exception:
        return None


def write_rdp_port(new_port):
    """将新端口写入注册表，成功返回 True"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, REG_KEY_PATH, 0,
            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
        )
        winreg.SetValueEx(key, REG_VALUE_NAME, 0, winreg.REG_DWORD, new_port)
        winreg.CloseKey(key)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 防火墙操作
# ---------------------------------------------------------------------------

def get_firewall_rules():
    """
    获取所有名称为 'Remote Desktop*' 的入站规则
    返回规则名称列表
    """
    try:
        result = subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "show", "rule",
                "name=all", "dir=in"
            ],
            capture_output=True, text=True, encoding="gbk",
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        rule_names = []
        lines = result.stdout.split("\n")
        current_name = None
        for line in lines:
            if line.strip().startswith("规则名称:"):
                current_name = line.strip().split(":", 1)[1].strip()
            elif line.strip().startswith("Rule Name:"):
                current_name = line.strip().split(":", 1)[1].strip()
            if current_name:
                # 只匹配与 Remote Desktop 相关的规则
                if "Remote Desktop" in current_name or "远程桌面" in current_name:
                    if current_name not in rule_names:
                        rule_names.append(current_name)
        return rule_names
    except Exception:
        return []


def add_firewall_rule(port, rule_name="Remote Desktop - Custom Port"):
    """为指定端口添加入站 TCP 规则，成功返回 True"""
    try:
        # 先尝试删除同名规则
        subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "delete", "rule",
                f"name={rule_name}", "dir=in"
            ],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        # 添加新规则
        result = subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "add", "rule",
                f"name={rule_name}",
                "dir=in",
                "protocol=TCP",
                f"localport={port}",
                "action=allow",
                "profile=any",
                "enable=yes"
            ],
            capture_output=True, text=True, encoding="gbk",
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        if result.returncode == 0 and "确定" in result.stdout:
            return True
        # 某些系统英文返回 "Ok."
        if result.returncode == 0 and "Ok" in result.stdout:
            return True
        return False
    except Exception:
        return False


def delete_firewall_rule(port):
    """删除旧端口相关的入站规则"""
    # 通过 netsh 按端口删除规则不太直接，遍历规则来定位
    rule_names = get_firewall_rules()
    deleted_any = False

    for rule_name in rule_names:
        try:
            # 获取规则详情，检查端口是否匹配
            result = subprocess.run(
                [
                    "netsh", "advfirewall", "firewall", "show", "rule",
                    f"name={rule_name}", "dir=in", "verbose"
                ],
                capture_output=True, text=True, encoding="gbk",
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if str(port) in result.stdout and "TCP" in result.stdout:
                subprocess.run(
                    [
                        "netsh", "advfirewall", "firewall", "delete", "rule",
                        f"name={rule_name}", "dir=in"
                    ],
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                deleted_any = True
        except Exception:
            continue

    return deleted_any


# ---------------------------------------------------------------------------
# GUI 界面
# ---------------------------------------------------------------------------

class RdpPortChangerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("远程桌面端口修改工具")
        self.root.resizable(False, False)

        # 窗口居中
        win_w, win_h = 480, 380
        scr_w = self.root.winfo_screenwidth()
        scr_h = self.root.winfo_screenheight()
        x = (scr_w - win_w) // 2
        y = (scr_h - win_h) // 2
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

        # 设置图标/风格
        style = ttk.Style()
        style.theme_use("vista")

        # 标题帧
        title_frame = ttk.Frame(self.root, padding=15)
        title_frame.pack(fill=tk.X)
        ttk.Label(
            title_frame, text="Windows 远程桌面端口配置",
            font=("Microsoft YaHei", 14, "bold")
        ).pack()

        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=15)

        # 当前端口显示区域
        current_frame = ttk.LabelFrame(self.root, text="当前端口", padding=12)
        current_frame.pack(fill=tk.X, padx=15, pady=(12, 0))

        self.current_port_var = tk.StringVar(value="正在读取...")
        port_display = ttk.Label(
            current_frame,
            textvariable=self.current_port_var,
            font=("Consolas", 24, "bold"),
            foreground="#0078D4"
        )
        port_display.pack(pady=5)

        # 输入区域
        input_frame = ttk.LabelFrame(self.root, text="修改端口", padding=12)
        input_frame.pack(fill=tk.X, padx=15, pady=(10, 0))

        input_row = ttk.Frame(input_frame)
        input_row.pack(fill=tk.X)

        ttk.Label(input_row, text="新端口号:", font=("Microsoft YaHei", 10)).pack(
            side=tk.LEFT, padx=(0, 8)
        )

        self.port_entry_var = tk.StringVar()
        self.port_entry = ttk.Entry(
            input_row,
            textvariable=self.port_entry_var,
            font=("Consolas", 16),
            width=10,
            justify=tk.CENTER
        )
        self.port_entry.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Label(
            input_row, text="(范围: 1024 - 65535)",
            font=("Microsoft YaHei", 8),
            foreground="gray"
        ).pack(side=tk.LEFT)

        # 提示标签
        self.hint_var = tk.StringVar(value="")
        hint_label = ttk.Label(
            self.root,
            textvariable=self.hint_var,
            font=("Microsoft YaHei", 8),
            foreground="gray"
        )
        hint_label.pack(pady=(4, 0))

        # 按钮区域
        btn_frame = ttk.Frame(self.root, padding=15)
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.apply_btn = ttk.Button(
            btn_frame, text="应用修改",
            command=self.apply_changes, width=14
        )
        self.apply_btn.pack(side=tk.RIGHT, padx=(6, 0))

        # 绑定回车键
        self.root.bind("<Return>", lambda e: self.apply_changes())

        # 启动时读取端口
        self.root.after(100, self.refresh_current_port)

    def refresh_current_port(self):
        """刷新当前端口显示"""
        port = read_rdp_port()
        if port is not None:
            self.current_port_var.set(str(port))
        else:
            self.current_port_var.set("读取失败")
            self.hint_var.set("⚠ 无法读取注册表，请以管理员权限运行")

    def validate_port(self, port_str):
        """校验端口号"""
        if not port_str.isdigit():
            return False, "端口号必须为整数"
        port = int(port_str)
        if port < 1024 or port > 65535:
            return False, "端口号必须在 1024-65535 之间"
        if port == 3389:
            # 额外确认
            resp = messagebox.askyesno(
                "确认",
                f"你正要将端口改为默认值 3389。\n通常建议使用非默认端口以提高安全性。\n\n确认继续？"
            )
            if not resp:
                return False, "已取消"
        return True, ""

    def apply_changes(self):
        """执行端口修改"""
        new_port_str = self.port_entry_var.get().strip()

        if not new_port_str:
            messagebox.showwarning("输入为空", "请输入新的端口号")
            return

        # 校验
        valid, msg = self.validate_port(new_port_str)
        if not valid:
            messagebox.showwarning("输入无效", msg)
            return

        new_port = int(new_port_str)

        # 读取当前端口
        old_port = read_rdp_port()
        if old_port is None:
            messagebox.showerror("错误", "无法读取当前端口，请确认以管理员权限运行")
            return

        if new_port == old_port:
            messagebox.showinfo("未更改", f"端口号 {new_port} 已经是当前端口，无需修改")
            return

        # 确认操作
        confirm = messagebox.askyesno(
            "确认修改",
            f"当前 RDP 端口: {old_port}\n"
            f"新的 RDP 端口: {new_port}\n\n"
            f"将执行以下操作：\n"
            f"  1. 修改注册表端口号\n"
            f"  2. 添加新端口的防火墙规则\n"
            f"  3. 尝试删除旧端口 {old_port} 的防火墙规则\n\n"
            f"确认继续？"
        )
        if not confirm:
            return

        # 禁用按钮，防止重复点击
        self.apply_btn.config(state=tk.DISABLED, text="操作中...")
        self.root.update()

        success = True
        messages = []

        # 步骤 1：写入注册表
        if write_rdp_port(new_port):
            messages.append(f"✓ 注册表已更新：端口 {old_port} → {new_port}")
        else:
            messages.append(f"✗ 注册表写入失败")
            success = False

        # 步骤 2：添加入站规则
        if add_firewall_rule(new_port):
            messages.append(f"✓ 防火墙已开放端口 {new_port}")
        else:
            messages.append(f"✗ 防火墙规则添加可能失败（或已存在同名规则）")

        # 步骤 3：删除旧端口规则
        if old_port != new_port:
            deleted = delete_firewall_rule(old_port)
            if deleted:
                messages.append(f"✓ 已删除旧端口 {old_port} 的防火墙规则")
            else:
                messages.append(f"! 未找到旧端口 {old_port} 的防火墙规则或删除失败")

        # 恢复按钮
        self.apply_btn.config(state=tk.NORMAL, text="应用修改")

        # 刷新显示
        self.refresh_current_port()
        self.port_entry_var.set("")

        if success:
            messagebox.showinfo(
                "操作完成",
                "\n".join(messages) +
                "\n\n⚠ 修改已生效，请重启计算机使其完全生效\n"
                "（远程桌面服务重启后新端口才能使用）"
            )
        else:
            messagebox.showerror(
                "部分操作失败",
                "\n".join(messages)
            )

    def run(self):
        self.root.mainloop()


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def main():
    # 检查管理员权限，如果不足则自动提权
    if not is_admin():
        answer = messagebox.askyesno(
            "需要管理员权限",
            "此工具需要管理员权限才能修改注册表和防火墙规则。\n\n"
            "是否以管理员权限重新启动？\n"
            "（选择「否」将直接退出）"
        )
        if answer:
            run_as_admin()
        sys.exit(0)

    # 有管理员权限，启动 GUI
    gui = RdpPortChangerGUI()
    gui.run()


if __name__ == "__main__":
    # 允许直接双击运行
    if "--console" not in sys.argv:
        # 隐藏控制台窗口（仅对 .py 双击运行有效，打包后不需要）
        try:
            import win32gui
            import win32con
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
        except Exception:
            pass

    main()
