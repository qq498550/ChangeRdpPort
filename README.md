# Windows 远程桌面端口修改工具

一键查看并修改 Windows 远程桌面（RDP）端口号，自动更新注册表和防火墙规则。

## 功能

- 读取并显示当前 RDP 端口号
- 允许输入新端口号（1024-65535）
- 自动修改注册表 `HKLM\...\RDP-Tcp\PortNumber`
- 自动为新端口添加 Windows 防火墙入站规则（TCP）
- 自动删除旧端口的防火墙规则
- 操作完成后提示重启

## 运行环境

- Windows 7/8/10/11
- Python 3.8+（源码运行）
- 或直接使用打包好的 exe（无需 Python）

## 使用方式

### 方式一：直接运行 exe（推荐）

下载 `dist/ChangeRdpPort.exe`，右键以**管理员身份运行**。

### 方式二：Python 源码运行

```bash
python ChangeRdpPort.py
```

程序会自动检测管理员权限，如权限不足会提示提权。

## 打包为 EXE

```bash
# 安装 PyInstaller
pip install pyinstaller

# 运行打包脚本
build.bat

# 或手动执行：
pyinstaller --onefile --windowed --name "ChangeRdpPort" --uac-admin ChangeRdpPort.py
```

打包后的 exe 在 `dist/ChangeRdpPort.exe`。

## 注意事项

- **必须以管理员权限运行**，否则无法修改注册表和防火墙
- 建议使用 1024-65535 范围内的非默认端口（默认 3389）
- 修改后需要**重启计算机**，新端口才能生效
- 建议重启前确认防火墙规则已正确生效（控制面板查看）
