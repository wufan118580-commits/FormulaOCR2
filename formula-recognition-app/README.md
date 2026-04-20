# Formula Recognition Desktop App (API-based)

这是一个基于公式识别 API 的桌面应用程序，提供与 pix2tex 类似的图形界面，但识别功能依赖于外部 API。

## 功能

- 截取屏幕区域（支持矩形选择）
- 拖放图像文件进行识别
- 从剪贴板粘贴图像
- 识别结果以 LaTeX 形式显示，并支持多种格式：
  - Raw（原始 LaTeX）
  - LaTeX-$（行内公式）
  - LaTeX-$$（块公式）
  - Sympy（转换为 Sympy 表达式）
- 实时预览识别结果（使用 MathJax 渲染）
- 快捷键：Alt+S 快速截图

## 安装

### 前提条件
- Python 3.7 或更高版本
- 支持的操作系统：Windows、Linux、macOS

### 步骤
1. 克隆或下载本仓库
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 确保有一个可用的公式识别 API 服务（例如，基于 pix2tex 的 API 服务）

### 配置
编辑 `config.py` 文件，设置 API 地址和其他参数：
```python
API_CONFIG = {
    # 识别 API 的 URL（默认指向公网服务）
    'api_url': 'http://42.194.146.142:8000/api/v1/formula/recognize',
    # 请求超时时间（秒）
    'api_timeout': 30,
    # API 密钥（必需）
    'api_key': 'sk-你的密钥',
}
```
也可以通过环境变量设置：
```bash
export FORMULA_API_URL=http://42.194.146.142:8000/api/v1/formula/recognize
export FORMULA_API_KEY=sk-你的密钥
export FORMULA_API_TIMEOUT=30
```

## 运行

### 直接运行
```bash
python main.py
```

### 使用启动脚本
- **Windows**：双击 `run.bat` 或命令行中运行 `.\run.bat`
- **Linux/macOS**：在终端中运行 `./run.sh`（首次运行前可能需要执行 `chmod +x run.sh`）

启动脚本中已包含环境变量设置的示例，您可以根据需要取消注释并修改。

## API 接口要求
应用程序连接的 API 服务（公网IP：42.194.146.142:8000）需支持以下接口：

### 识别公式
- 端点：POST `/api/v1/formula/recognize`
- 认证头：`X-API-Key: sk-你的密钥`
- 请求：multipart/form-data，包含一个名为 `image` 的图像文件（PNG、JPEG 等）
- 响应：JSON 格式，支持以下任意一种结构：
  ```json
  {"success": true, "latex": "\\frac{1}{2}"}
  ```
  或
  ```json
  {"latex": "\\frac{1}{2}"}
  ```
  或
  ```json
  {"data": {"latex": "\\frac{1}{2}"}}
  ```
  失败时：
  ```json
  {"success": false, "error": "error message"}
  ```

### LaTeX 转 MathML（应用未使用，但 API 提供）
- 端点：POST `/api/v1/formula/convert`
- 认证头：`X-API-Key: sk-你的密钥`
- 请求：JSON，包含 `latex` 字段
- 响应：JSON，包含 `mathml` 字段

### 快速测试
```bash
# 识别公式（带认证）
curl -X POST \
  -H "X-API-Key: sk-你的密钥" \
  -F "image=@formula.png" \
  http://42.194.146.142:8000/api/v1/formula/recognize

# LaTeX 转 MathML（带认证）
curl -X POST \
  -H "Content-Type: application/json" \
  -H "X-API-Key: sk-你的密钥" \
  -d '{"latex": "E = mc^2"}' \
  http://42.194.146.142:8000/api/v1/formula/convert
```

## 构建可执行文件（可选）

### 快速开始
```bash
# 安装PyInstaller
pip install pyinstaller

# 基础打包
pyinstaller --onefile --windowed --name FormulaRecognition main.py
```

### 详细打包指南
详细打包说明请查看 [packaging_guide.md](packaging_guide.md)，包括：
- Windows/Linux/macOS打包步骤
- 常见问题解决
- PyQt6 WebEngine特殊处理
- 优化建议

### 使用打包脚本
```bash
# Windows
.\build_exe.bat

# Linux/macOS
chmod +x build_exe.sh
./build_exe.sh
```

### 重要提示
1. **PyQt6 WebEngine**：打包后需要确保系统有相应的WebEngine依赖
2. **文件大小**：由于包含Qt库，打包文件较大（约50-100MB）
3. **测试**：打包后务必测试截图、公式渲染和API连接功能

## 注意事项
- 在 Linux 系统上，可能需要安装截图工具（如 gnome-screenshot、spectacle、grim+slurp）以获得更好的截图体验。
- 如果使用 Wayland 显示服务器，可能需要设置 `SCREENSHOT_TOOL` 环境变量。
- 应用使用 Qt WebEngine 渲染 MathJax，请确保系统已安装必要的 Qt 库。

## 许可证
本项目基于 pix2tex 的 GUI 代码修改，遵循原项目的许可证（MIT）。