# 公式识别软件打包指南

本指南说明如何将Python应用打包为独立的可执行文件。

## 准备工作

### 1. 安装必备软件

#### Windows
1. **Python 3.7+** - 从 [python.org](https://www.python.org/downloads/) 下载安装
2. **PyInstaller** - 打包工具
   ```bash
   pip install pyinstaller
   ```
3. **VC++ Redistributable** - PyQt6 WebEngine需要，从微软官网下载

#### Linux
```bash
# 安装系统依赖（Ubuntu/Debian）
sudo apt-get update
sudo apt-get install python3-pip python3-venv
sudo apt-get install libgl1-mesa-glx  # OpenGL支持

# 安装PyInstaller
pip3 install pyinstaller
```

#### macOS
```bash
# 安装Homebrew（如果未安装）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装Python和PyInstaller
brew install python
pip3 install pyinstaller
```

### 2. 准备虚拟环境（推荐）
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate

# 安装项目依赖
pip install -r requirements.txt
```

## 打包方法

### 方法1：使用提供的打包脚本

#### Windows
```bash
# 运行打包脚本
.\build_exe.bat
```

打包完成后，在 `dist/` 目录下会生成：
- `FormulaRecognition.exe` - 主程序可执行文件
- `config.py` - 配置文件（可编辑）

#### Linux/macOS
```bash
# 使脚本可执行
chmod +x build_exe.sh

# 运行打包脚本
./build_exe.sh
```

### 方法2：手动使用PyInstaller

#### 基础命令（单文件）
```bash
# Windows/Linux/macOS通用
pyinstaller --onefile --windowed --name FormulaRecognition main.py
```

#### 包含资源文件
```bash
pyinstaller \
    --onefile \
    --windowed \
    --name FormulaRecognition \
    --add-data "resources:resources" \
    --add-data "config.py:." \
    --hidden-import PyQt6.QtWebEngineWidgets \
    --hidden-import PyQt6.QtWebEngineCore \
    main.py
```

### 方法3：使用spec文件（高级）
```bash
# 生成spec文件
pyinstaller --onefile --windowed main.py

# 编辑生成的main.spec文件，然后重新打包
pyinstaller main.spec
```

或使用我们预先配置的spec文件：
```bash
pyinstaller formula_recognition.spec
```

## 特别注意事项

### PyQt6 WebEngine 处理
PyQt6 WebEngine组件需要额外处理。如果打包后WebEngine无法工作：

1. **Windows**: 确保安装了VC++ Redistributable
2. **Linux**: 安装WebEngine依赖
   ```bash
   # Ubuntu/Debian
   sudo apt-get install libqt5webengine5 libqt5webenginecore5
   
   # Fedora
   sudo dnf install qt5-qtwebengine
   ```

### 常见问题与解决

#### 1. 打包文件过大
PyQt6应用打包后文件较大是正常的（约50-100MB），因为包含了Qt库。

#### 2. 运行时缺少DLL（Windows）
错误：`VCRUNTIME140_1.dll not found`
解决方案：安装 [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

#### 3. WebEngine无法加载（黑屏）
解决方案：
- 使用目录模式而非单文件模式：移除 `--onefile` 参数
- 确保WebEngine数据文件被正确包含

#### 4. 截图功能失效
解决方案：
- Windows：确保有可用的截图工具
- Linux：安装 `gnome-screenshot` 或 `spectacle`
  ```bash
  sudo apt-get install gnome-screenshot
  ```

## 优化建议

### 减小文件大小
```bash
# 使用UPX压缩（需要安装UPX）
pyinstaller --onefile --windowed --upx-dir=/path/to/upx main.py
```

### 目录模式（更稳定）
```bash
# 生成目录而非单文件
pyinstaller --windowed --name FormulaRecognition main.py
```

目录模式下，所有依赖文件都在 `dist/FormulaRecognition/` 目录中，更容易调试。

## 测试打包结果

1. **运行测试**：
   ```bash
   # Windows
   .\dist\FormulaRecognition.exe
   
   # Linux
   ./dist/FormulaRecognition
   
   # macOS
   open dist/FormulaRecognition.app
   ```

2. **检查功能**：
   - [ ] 主窗口正常显示
   - [ ] 截图功能正常
   - [ ] 公式渲染正常（MathJax）
   - [ ] API连接正常
   - [ ] 系统托盘功能正常

## 发布说明

### 文件结构（发布包）
```
FormulaRecognition_发布包/
├── FormulaRecognition.exe（或FormulaRecognition/目录）
├── README_用户指南.txt
├── config.py（配置文件示例）
└── resources/（资源目录）
```

### 用户指南要点
1. **系统要求**：Windows 10+, macOS 10.14+, Ubuntu 18.04+ 
2. **网络要求**：需要互联网连接访问API
3. **API配置**：编辑config.py设置API密钥
4. **截图工具**：Linux用户可能需要安装额外软件

## 故障排除

### 打包失败
1. 检查Python版本（需要3.7+）
2. 检查依赖是否全部安装
3. 尝试在干净虚拟环境中打包

### 运行崩溃
1. 查看错误日志（Windows事件查看器或终端输出）
2. 检查是否缺少系统依赖
3. 尝试以管理员权限运行

### 联系支持
如有问题，请提供：
1. 操作系统版本
2. Python版本
3. PyInstaller版本
4. 完整错误信息
```

## 附录：常用PyInstaller参数

| 参数 | 说明 |
|------|------|
| `--onefile` | 打包为单个exe文件 |
| `--windowed` | 不显示控制台窗口 |
| `--name NAME` | 指定输出名称 |
| `--icon FILE.ico` | 设置应用图标 |
| `--add-data SRC:DEST` | 添加数据文件 |
| `--hidden-import MODULE` | 添加隐藏导入 |
| `--exclude-module MODULE` | 排除模块 |
| `--upx` | 使用UPX压缩 |
| `--clean` | 清理临时文件 |