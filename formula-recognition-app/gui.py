from shutil import which
import io
import subprocess
import sys
import os
import re
import tempfile
import requests
from PyQt6 import QtCore, QtGui
from PyQt6.QtCore import Qt, pyqtSlot, pyqtSignal, QThread, QTimer, QEvent
from PyQt6.QtGui import QGuiApplication, QAction
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings, QWebEngineProfile
import urllib.parse
from PyQt6.QtWidgets import QMainWindow, QApplication, QMessageBox, QVBoxLayout, QWidget, \
    QPushButton, QTextEdit, QFormLayout, QHBoxLayout, QDoubleSpinBox, QLabel, QRadioButton, \
    QDialog, QLineEdit, QDialogButtonBox, QSystemTrayIcon, QMenu, QStyle
from pynput.mouse import Controller

from PIL import ImageGrab, Image, ImageEnhance
import numpy as np
from latex2sympy2 import latex2sympy

# 不再导入 pix2tex.cli，改为使用 API
# from pix2tex import cli
# from pix2tex.utils import in_model_path

import resources.resources

ACCEPTED_IMAGE_SUFFIX = ['png', 'jpg', 'jpeg']


def to_sympy(latex):
    normalized = re.sub(r'operatorname\*{(\w+)}', '\g<1>', latex)
    sympy_expr = latex2sympy(f'${normalized}$')
    return sympy_expr


class WebView(QWebEngineView):
    def __init__(self, app) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self._app = app
        # 启用本地文件访问 - 使用兼容性设置
        settings = self.settings()
        try:
            # 获取 QWebEngineSettings.WebAttribute 枚举
            from PyQt6.QtWebEngineCore import QWebEngineSettings
            # 打印所有 WebAttribute 以便调试
            print("可用的 WebEngineSettings.WebAttribute 枚举:")
            for attr_name in dir(QWebEngineSettings):
                if attr_name.startswith('WebAttribute'):
                    print(f"  - {attr_name}")

            # 尝试设置常用属性（不同 PyQt6 版本可能有差异）
            attrs_to_try = [
                ('LocalContentCanAccessFileUrls', True),
                ('LocalContentCanAccessRemoteUrls', True),
                ('AllowFileAccessFromFileUrls', True),
                ('AllowUniversalAccessFromFileUrls', True),
                ('AllowWindowActivationFromJavaScript', True),
            ]
            for attr_name, value in attrs_to_try:
                try:
                    # 尝试直接属性访问
                    attr = getattr(QWebEngineSettings, attr_name, None)
                    if attr is not None:
                        settings.setAttribute(attr, value)
                        print(f"设置 WebEngine 属性: {attr_name}={value}")
                    else:
                        # 尝试作为 WebAttribute 的子属性
                        web_attr_name = 'WebAttribute.' + attr_name
                        try:
                            # 通过 getattr 获取嵌套属性
                            attr = getattr(QWebEngineSettings, 'WebAttribute')
                            attr = getattr(attr, attr_name, None)
                            if attr is not None:
                                settings.setAttribute(attr, value)
                                print(f"设置 WebEngine 属性（通过WebAttribute）: {attr_name}={value}")
                        except:
                            pass
                except Exception as e:
                    print(f"设置属性失败 {attr_name}: {e}")
        except Exception as e:
            print(f"WebEngine 设置失败: {e}")
            # 继续，不影响主要功能

        # 允许加载本地文件（如果可用）
        try:
            profile = self.page().profile()
            # 新版 PyQt6 可能没有 setPermissionPolicy，忽略错误
            if hasattr(profile, 'setPermissionPolicy'):
                profile.setPermissionPolicy(QWebEngineProfile.PermissionPolicy.Allow)
                print("设置 Profile 权限策略")
        except Exception as e:
            print(f"Profile 权限设置失败: {e}")

    def dragEnterEvent(self, event):
        if event.mimeData().urls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        self._app.returnFromMimeData(urls)


class App(QMainWindow):
    isProcessing = False

    def __init__(self, config=None):
        super().__init__()
        self.config = config or {}
        self.api_url = self.config.get('api_url', 'http://42.194.146.142:8000/api/v1/formula/recognize')
        self.api_timeout = self.config.get('api_timeout', 30)
        self.api_key = self.config.get('api_key', '')
        self.current_image = None  # 保存当前正在识别的图像（PIL Image 对象）
        self.quitting = False  # 标记是否正在退出应用程序
        # 检查配置
        if not self.api_key:
            print("警告：API 密钥未设置，请设置 FORMULA_API_KEY 环境变量或在 config.py 中配置")
        print(f"API 端点：{self.api_url}")
        self.initUI()
        self.snipWidget = None  # Lazy initialization
        self.show()

    def initUI(self):
        self.setWindowTitle("Formula Recognition (API)")
        # 设置图标，如果存在的话
        import os
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources', 'icon.svg')
        if os.path.exists(icon_path):
            QApplication.setWindowIcon(QtGui.QIcon(icon_path))
        self.left = 300
        self.top = 300
        self.width = 500
        self.height = 300
        self.setGeometry(self.left, self.top, self.width, self.height)
        self.format_type = 'LaTeX-$'
        self.raw_prediction = ''

        # 创建 LaTeX 显示
        self.webView = WebView(self)
        self.webView.setHtml("")
        self.webView.setMinimumHeight(80)

        # 创建文本框
        self.textbox = QTextEdit(self)
        self.textbox.textChanged.connect(self.onTextboxChange)
        self.textbox.setMinimumHeight(40)
        self.format_textbox = QTextEdit(self)
        self.format_textbox.textChanged.connect(self.onFormatTextboxChange)
        self.format_textbox.setMinimumHeight(40)

        # 格式类型
        format_types = QHBoxLayout()
        self.format_label = QLabel('Format:', self)
        self.format_type0 = QRadioButton('Raw', self)
        self.format_type0.toggled.connect(self.onFormatChange)
        self.format_type1 = QRadioButton('LaTeX-$', self)
        self.format_type1.setChecked(True)
        self.format_type1.toggled.connect(self.onFormatChange)
        self.format_type2 = QRadioButton('LaTeX-$$', self)
        self.format_type2.toggled.connect(self.onFormatChange)
        self.format_type3 = QRadioButton('Sympy', self)
        self.format_type3.toggled.connect(self.onFormatChange)
        format_types.addWidget(self.format_label)
        format_types.addWidget(self.format_type0)
        format_types.addWidget(self.format_type1)
        format_types.addWidget(self.format_type2)
        format_types.addWidget(self.format_type3)

        # 错误输出
        self.error = QTextEdit(self)
        self.error.setReadOnly(True)
        self.error.setTextColor(Qt.GlobalColor.red)
        self.error.setMinimumHeight(12)

        # 温度参数（保留，但可能不需要，取决于API）
        self.tempField = QDoubleSpinBox(self)
        self.tempField.setValue(0.333)  # 默认温度
        self.tempField.setRange(0, 1)
        self.tempField.setSingleStep(0.1)

        # 创建截图按钮
        if sys.platform == "darwin":
            self.snipButton = QPushButton('Snip [Option+S]', self)
            self.snipButton.clicked.connect(self.onClick)
        else:
            self.snipButton = QPushButton('Snip [Alt+S]', self)
            self.snipButton.clicked.connect(self.onClick)

        self.shortcut = QtGui.QShortcut(QtGui.QKeySequence('Alt+S'), self)
        self.shortcut.activated.connect(self.onClick)

        # 创建重试按钮
        self.retryButton = QPushButton('Retry', self)
        self.retryButton.setEnabled(False)
        self.retryButton.clicked.connect(self.retryRecognition)

        # 创建布局
        centralWidget = QWidget()
        centralWidget.setMinimumWidth(200)
        self.setCentralWidget(centralWidget)

        lay = QVBoxLayout(centralWidget)
        lay.addWidget(self.webView, stretch=4)
        lay.addWidget(self.textbox, stretch=2)
        lay.addLayout(format_types)
        lay.addWidget(self.format_textbox, stretch=2)
        lay.addWidget(self.error, stretch=1)
        buttons = QHBoxLayout()
        buttons.addWidget(self.snipButton)
        buttons.addWidget(self.retryButton)
        lay.addLayout(buttons)
        settings = QFormLayout()
        settings.addRow('Temperature (if supported):', self.tempField)
        # 设置按钮
        self.settingsButton = QPushButton('API Settings...', self)
        self.settingsButton.clicked.connect(self.openSettings)
        settings.addRow('', self.settingsButton)
        lay.addLayout(settings)

        self.installEventFilter(self)

        # 创建系统托盘图标
        self.createTrayIcon()
        # 设置应用在最后一个窗口关闭时不退出（由托盘图标控制退出）
        QApplication.instance().setQuitOnLastWindowClosed(False)

    def createTrayIcon(self):
        """创建系统托盘图标和菜单"""
        import os
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources', 'icon.svg')

        # 创建托盘图标
        self.tray_icon = QSystemTrayIcon(self)
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QtGui.QIcon(icon_path))
        else:
            # 使用默认图标
            self.tray_icon.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))

        # 创建托盘菜单
        tray_menu = QMenu()

        show_action = QAction("显示窗口", self)
        show_action.triggered.connect(self.show)
        show_action.triggered.connect(self.raise_)
        show_action.triggered.connect(self.activateWindow)
        tray_menu.addAction(show_action)

        hide_action = QAction("隐藏窗口", self)
        hide_action.triggered.connect(self.hide)
        tray_menu.addAction(hide_action)

        tray_menu.addSeparator()

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.quitApplication)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.onTrayIconActivated)

        # 显示托盘图标
        self.tray_icon.show()

    def onTrayIconActivated(self, reason):
        """处理托盘图标激活事件（点击）"""
        # 同时支持单击（Trigger）和双击（DoubleClick）
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, 
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show()
            self.raise_()
            self.activateWindow()

    def quitApplication(self):
        """退出应用程序"""
        self.quitting = True  # 标记正在退出
        self.tray_icon.hide()  # 隐藏托盘图标
        QApplication.instance().quit()

    def closeEvent(self, event):
        """重写关闭事件，将窗口隐藏到系统托盘"""
        if self.quitting:
            # 正在退出应用程序，接受关闭事件
            event.accept()
            return

        # 用户点击关闭按钮，隐藏窗口到托盘
        event.ignore()  # 忽略默认关闭行为
        self.hide()  # 隐藏窗口

        # 只在窗口之前可见时显示通知（避免重复通知）
        if self.isVisible():
            self.tray_icon.showMessage(
                "公式识别工具",
                "应用程序已最小化到系统托盘。",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )

    def toggleProcessing(self, value=None):
        if value is None:
            self.isProcessing = not self.isProcessing
        else:
            self.isProcessing = value
        if self.isProcessing:
            text = 'Interrupt'
            func = self.interrupt
        else:
            if sys.platform == "darwin":
                text = 'Snip [Option+S]'
            else:
                text = 'Snip [Alt+S]'
            func = self.onClick
            self.retryButton.setEnabled(True)
        self.shortcut.setEnabled(not self.isProcessing)
        self.snipButton.setText(text)
        self.snipButton.clicked.disconnect()
        self.snipButton.clicked.connect(func)
        self.displayPrediction()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyRelease:
            if event.key() == Qt.Key.Key_V and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
                clipboard = QApplication.clipboard()
                img = clipboard.image()
                if not img.isNull():
                    self.returnSnip(Image.fromqimage(img))
                else:
                    self.returnFromMimeData(clipboard.mimeData().urls())

        return super().eventFilter(obj, event)

    @pyqtSlot()
    def onClick(self):
        self.hide()  # 隐藏窗口以便截图，不触发 closeEvent
        
        # 惰性初始化 SnipWidget
        if self.snipWidget is None:
            from gui import SnipWidget  # 本地导入避免循环
            self.snipWidget = SnipWidget(self)
        
        if os.environ.get('SCREENSHOT_TOOL') == "gnome-screenshot":
            self.snip_using_gnome_screenshot()
        elif os.environ.get('SCREENSHOT_TOOL') == "spectacle":
            self.snip_using_spectacle()
        elif os.environ.get('SCREENSHOT_TOOL') == "grim":
            self.snip_using_grim()
        elif os.environ.get('SCREENSHOT_TOOL') == "pil":
            self.snipWidget.snip()
        elif which('gnome-screenshot'):
            self.snip_using_gnome_screenshot()
        elif which('grim') and which('slurp'):
            self.snip_using_grim()
        else:
            self.snipWidget.snip()

    @pyqtSlot()
    def interrupt(self):
        if hasattr(self, 'thread'):
            self.thread.terminate()
            self.thread.wait()
            self.toggleProcessing(False)

    def snip_using_gnome_screenshot(self):
        try:
            with tempfile.NamedTemporaryFile() as tmp:
                subprocess.run(["gnome-screenshot", "--area", f"--file={tmp.name}"])
                self.returnSnip(Image.open(tmp.name))
        except:
            print(f"Failed to load saved screenshot! Did you cancel the screenshot?")
            print("If you don't have gnome-screenshot installed, please install it.")
            self.returnSnip()

    def snip_using_spectacle(self):
        try:
            with tempfile.NamedTemporaryFile() as tmp:
                subprocess.run(["spectacle", "-r", "-b", "-n", "-o", f"{tmp.name}"])
                self.returnSnip(Image.open(tmp.name))
        except:
            print(f"Failed to load saved screenshot! Did you cancel the screenshot?")
            print("If you don't have spectacle installed, please install it.")
            self.returnSnip()

    def snip_using_grim(self):
        try:
            p = subprocess.run('slurp',
                               check=True,
                               capture_output=True,
                               text=True)
            geometry = p.stdout.strip()

            p = subprocess.run(['grim', '-g', geometry, '-'],
                               check=True,
                               capture_output=True)
            self.returnSnip(Image.open(io.BytesIO(p.stdout)))
        except:
            print(f"Failed to load saved screenshot! Did you cancel the screenshot?")
            print("If you don't have slurp and grim installed, please install them.")
            self.returnSnip()

    def returnFromMimeData(self, urls):
        if not urls or not urls[0]:
            return

        image_url = urls[0]
        if image_url and image_url.scheme() == 'file' and image_url.fileName().split('.')[-1] in ACCEPTED_IMAGE_SUFFIX:
            image_path = image_url.toLocalFile()
            return self.returnSnip(Image.open(image_path))

    def returnSnip(self, img=None):
        """处理新的截图：保存图像并调用 API"""
        print(f"[DEBUG] returnSnip called: img={img}, type={type(img)}")
        self.toggleProcessing(True)
        self.retryButton.setEnabled(False)

        # 检查图像有效性
        if img is None or not isinstance(img, Image.Image):
            print(f"[ERROR] Invalid image for recognition: type={type(img)}")
            self.toggleProcessing(False)
            self.retryButton.setEnabled(True)
            self.show()
            msg = QMessageBox()
            msg.setWindowTitle("Invalid Image")
            msg.setText("No valid image provided. Please take a new screenshot.")
            msg.exec()
            return

        # 保存当前图像用于重试
        self.current_image = img
        print(f"[DEBUG] Saved current_image for retry, type={type(img)}")

        # 图像预处理
        try:
            width, height = img.size
            if width <= 0 or height <= 0:
                print(f"[WARN] Invalid image dimensions: {width}x{height}")
                self.toggleProcessing(False)
                self.retryButton.setEnabled(True)
                self.show()
                return

            if width < 100 or height < 100:  # 尺寸太小会导致识别错误
                scale_factor = max(100 / width, 100 / height)
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                contrast = ImageEnhance.Contrast(img)
                img = contrast.enhance(1.5)
                sharpness = ImageEnhance.Sharpness(img)
                img = sharpness.enhance(1.5)
        except Exception as e:
            print(f"[ERROR] Image preprocessing failed: {e}")
            # 继续使用原始图像

        self.show()

        # 在新的线程中调用 API
        self.thread = APIThread(img=img, api_url=self.api_url, api_key=self.api_key, timeout=self.api_timeout)
        self.thread.finished.connect(self.returnPrediction)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def retryRecognition(self):
        """重试识别：使用当前保存的图像再次调用 API"""
        print(f"[DEBUG] retryRecognition called, current_image type={type(self.current_image)}")
        if self.current_image is None or not isinstance(self.current_image, Image.Image):
            print("[ERROR] No valid image available for retry.")
            msg = QMessageBox()
            msg.setWindowTitle("Retry Failed")
            msg.setText("No valid image available for retry. Please take a new screenshot.")
            msg.exec()
            return

        # 使用保存的图像再次调用 returnSnip
        self.returnSnip(self.current_image)

    def returnPrediction(self, result):
        self.toggleProcessing(False)
        success, prediction = result["success"], result["prediction"]
        error = result.get("error", "")
        print(f"[DEBUG] returnPrediction: success={success}, prediction='{prediction}', error='{error}'")

        if success:
            self.raw_prediction = prediction
            self.textbox.setText(prediction)
            formatted = self.formatPrediction(prediction)
            self.format_textbox.setText(formatted)
            print(f"[DEBUG] Formatted prediction: '{formatted}'")
            self.displayPrediction(prediction)
            self.retryButton.setEnabled(True)
        else:
            self.webView.setHtml("")
            msg = QMessageBox()
            msg.setWindowTitle("Recognition Failed")
            # 构建详细错误信息
            error_details = "Prediction failed."
            if error:
                error_details += f"\n\nError details:\n{error}"
            # 检查 API 密钥是否为空
            if not self.api_key:
                error_details += "\n\nWarning: API key is not set. Please set it in API Settings."
            msg.setText(error_details)
            msg.exec()

    def onFormatChange(self):
        rb = self.sender()

        if rb.isChecked():
            self.format_type = rb.text()
            self.format_textbox.setText(self.formatPrediction(self.raw_prediction))

    def formatPrediction(self, prediction, format_type=None):
        self.error.setText("")
        prediction = prediction or self.format_textbox.toPlainText()

        raw = prediction.strip('$')
        if len(raw) == 0:
            return ''

        format_type = format_type or self.format_type
        if format_type == "Raw":
            formatted = raw
        elif format_type == "LaTeX-$":
            formatted = f"${raw}$"
        elif format_type == "LaTeX-$$":
            formatted = f"$${raw}$$"
        elif format_type == "MathJax":
            formatted = raw
        elif format_type == "Sympy":
            try:
                formatted = str(to_sympy(raw))
            except Exception as e:
                print(e)
                formatted = raw
                self.error.setText("Failed to parse Sympy expr.")
        else:
            return raw

        return formatted

    def onTextboxChange(self):
        text = self.textbox.toPlainText()
        new_raw_prediction = self.formatPrediction(text, "Raw")
        if new_raw_prediction != self.raw_prediction:
            self.raw_prediction = new_raw_prediction
            self.format_textbox.setText(self.formatPrediction(self.raw_prediction))
            self.displayPrediction()

    def onFormatTextboxChange(self):
        text = self.format_textbox.toPlainText()
        clipboard = QApplication.clipboard()
        clipboard.setText(text)

    def displayPrediction(self, prediction=None):
        import os
        import base64

        print(f"[DEBUG] displayPrediction called: isProcessing={self.isProcessing}, prediction='{prediction}'")

        base_dir = os.path.dirname(os.path.abspath(__file__))

        # 使用嵌入的 MathJax 资源（qrc://）
        mathjax_url = 'qrc:/MathJax.js'
        print(f'使用嵌入的 MathJax 资源: {mathjax_url}')

        # 处理图标 - 如果本地文件存在则使用，否则使用内联 SVG
        icon_path = os.path.join(base_dir, 'resources', 'processing-icon-anim.svg')
        icon_url = ''
        if os.path.exists(icon_path):
            try:
                with open(icon_path, 'rb') as f:
                    icon_content = f.read()
                # SVG 文件可以作为 data URL 嵌入
                icon_b64 = base64.b64encode(icon_content).decode('utf-8')
                icon_url = f'data:image/svg+xml;base64,{icon_b64}'
                print(f'使用本地图标文件')
            except Exception as e:
                print(f'读取图标文件失败: {e}')
                # 使用默认内联 SVG
                icon_svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50" viewBox="0 0 50 50">
                    <circle cx="25" cy="25" r="20" stroke="#007bff" stroke-width="3" fill="none">
                        <animate attributeName="stroke-dashoffset" from="0" to="126" dur="1s" repeatCount="indefinite"/>
                        <animate attributeName="stroke-dasharray" values="5,5;100,100;5,5" dur="3s" repeatCount="indefinite"/>
                    </circle>
                    <circle cx="25" cy="25" r="15" stroke="#28a745" stroke-width="2" fill="none">
                        <animate attributeName="stroke-dashoffset" from="0" to="94" dur="1.5s" repeatCount="indefinite"/>
                        <animateTransform attributeName="transform" type="rotate" from="0 25 25" to="360 25 25" dur="2s" repeatCount="indefinite"/>
                    </circle>
                </svg>'''
                icon_b64 = base64.b64encode(icon_svg.encode('utf-8')).decode('utf-8')
                icon_url = f'data:image/svg+xml;base64,{icon_b64}'
        else:
            # 使用内联 SVG 作为占位符
            icon_svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50" viewBox="0 0 50 50">
                <circle cx="25" cy="25" r="20" stroke="#007bff" stroke-width="3" fill="none">
                    <animate attributeName="stroke-dashoffset" from="0" to="126" dur="1s" repeatCount="indefinite"/>
                    <animate attributeName="stroke-dasharray" values="5,5;100,100;5,5" dur="3s" repeatCount="indefinite"/>
                </circle>
                <circle cx="25" cy="25" r="15" stroke="#28a745" stroke-width="2" fill="none">
                    <animate attributeName="stroke-dashoffset" from="0" to="94" dur="1.5s" repeatCount="indefinite"/>
                    <animateTransform attributeName="transform" type="rotate" from="0 25 25" to="360 25 25" dur="2s" repeatCount="indefinite"/>
                </circle>
            </svg>'''
            icon_b64 = base64.b64encode(icon_svg.encode('utf-8')).decode('utf-8')
            icon_url = f'data:image/svg+xml;base64,{icon_b64}'

        if self.isProcessing:
            pageSource = f"""<center>
            <img src="{icon_url}" width="50", height="50">
            </center>"""
            print(f"[DEBUG] Showing processing icon")
        else:
            if prediction is None:
                prediction = self.textbox.toPlainText().strip('$')
            # 如果预测为空，显示占位符
            if not prediction or prediction.strip() == '':
                prediction = '\\text{No formula recognized}'
                print("[DEBUG] Empty prediction, using placeholder")
            print(f"[DEBUG] Rendering formula: '{prediction}'")
            # 添加 MathJax 加载检查和超时重试
            pageSource = f"""
            <html>
            <head>
            <script id="MathJax-script" src="{mathjax_url}" onerror="loadMathJaxFromCDN(this)"></script>
            <script>
            console.log('MathJax script loaded from: {mathjax_url}');
            // 备用 CDN URL
            var mathjaxCDN = 'https://cdnjs.cloudflare.com/ajax/libs/mathjax/2.7.9/MathJax.js?config=TeX-AMS-MML_HTMLorMML';
            function loadMathJaxFromCDN(scriptElem) {{
                console.log('MathJax 加载失败，尝试 CDN');
                scriptElem.src = mathjaxCDN;
                scriptElem.onerror = null; // 防止循环
            }}
            // 检查 MathJax 是否加载成功
            var mathjaxLoaded = false;
            var checkInterval = setInterval(function() {{
                if (typeof MathJax !== 'undefined') {{
                    clearInterval(checkInterval);
                    mathjaxLoaded = true;
                    console.log('MathJax 加载成功');
                    // 配置并渲染公式
                    MathJax.Hub.Config({{messageStyle: 'none',tex2jax: {{preview: 'none'}}}});
                    MathJax.Hub.Queue(
                        function () {{
                            console.log('MathJax rendering equation');
                            document.getElementById("equation").style.visibility = "";
                        }}
                    );
                }}
            }}, 100);

            // 10秒后超时
            setTimeout(function() {{
                if (!mathjaxLoaded) {{
                    clearInterval(checkInterval);
                    console.error('MathJax 加载超时');
                    // 直接显示公式（无渲染）
                    document.getElementById("equation").style.visibility = "";
                    document.getElementById("equation").style.color = "red";
                    document.getElementById("equation").innerHTML = '{prediction}';
                }}
            }}, 10000);
            </script>
            </head>
            <body>
            <div id="equation" style="font-size:1em; visibility:hidden">$${prediction}$$</div>
            </body>
            </html>
            """
        print(f"[DEBUG] Setting webView HTML, length={len(pageSource)}")
        self.webView.setHtml(pageSource)

    def openSettings(self):
        """打开 API 设置对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle("API Settings")
        layout = QVBoxLayout()

        form = QFormLayout()
        url_edit = QLineEdit(self.api_url)
        key_edit = QLineEdit(self.api_key)
        key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("API URL:", url_edit)
        form.addRow("API Key:", key_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        dialog.setLayout(layout)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_url = url_edit.text().strip()
            new_key = key_edit.text().strip()
            if new_url:
                self.api_url = new_url
            if new_key != self.api_key:
                self.api_key = new_key
            print("API settings updated.")


class APIThread(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, img, api_url, api_key='', timeout=30):
        super().__init__()
        print(f"[APIThread] Initialized with img type: {type(img)}, value: {img}")
        self.img = img
        self.api_url = api_url
        self.api_key = api_key
        self.timeout = timeout

    def run(self):
        try:
            print(f"[API] Sending image to {self.api_url}")
            # 检查图像类型
            if not isinstance(self.img, Image.Image):
                error_msg = f"Invalid image object: type={type(self.img)}, value={self.img}"
                print(f"[API] ERROR: {error_msg}")
                raise ValueError(error_msg)

            # 将图像转换为字节流
            img_byte_arr = io.BytesIO()
            if self.img.mode != 'RGB':
                self.img = self.img.convert('RGB')
            self.img.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()

            # 发送 POST 请求到 API（带认证）
            files = {'image': ('image.png', img_byte_arr, 'image/png')}
            headers = {}
            if self.api_key:
                headers['X-API-Key'] = self.api_key
            response = requests.post(self.api_url, files=files, headers=headers, timeout=self.timeout)
            print(f"[API] Status code: {response.status_code}")
            response.raise_for_status()
            result = response.json()
            print(f"[API] Response JSON: {result}")
            # 支持多种响应格式
            prediction = ''
            success = False

            # 检查各种可能的 LaTeX 位置
            possible_sources = [
                # 1. data.latex（最常见的情况）
                lambda r: r.get('data', {}).get('latex') if 'data' in r else None,
                # 2. 顶层 latex
                lambda r: r.get('latex'),
                # 3. data.preview（可能包含 $...$）
                lambda r: (r.get('data', {}).get('preview') if 'data' in r else None),
                # 4. 顶层 preview
                lambda r: r.get('preview'),
            ]

            for source in possible_sources:
                candidate = source(result)
                if candidate and candidate.strip():
                    prediction = candidate
                    # 如果是预览格式（包含 $ 符号），移除 $
                    if prediction.startswith('$') and prediction.endswith('$'):
                        prediction = prediction[1:-1]
                    success = True
                    break

            # 如果以上都没找到，但 API 返回 success=True，尝试从原始响应中查找
            if not success and result.get('success'):
                # 深度搜索所有嵌套字典中的 'latex' 或 'preview' 字段
                def deep_search(obj):
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            if key in ['latex', 'preview'] and value and str(value).strip():
                                return value
                            result = deep_search(value)
                            if result:
                                return result
                    elif isinstance(obj, list):
                        for item in obj:
                            result = deep_search(item)
                            if result:
                                return result
                    return None

                found = deep_search(result)
                if found:
                    prediction = found
                    if prediction.startswith('$') and prediction.endswith('$'):
                        prediction = prediction[1:-1]
                    success = True

            # 如果还是没找到，但 result 有 'success': True，可能表示识别失败或无公式
            if not success and result.get('success'):
                print("[API] API returned success=True but no latex found")
            if success:
                print(f"[API] Prediction raw: '{prediction}'")
                # 替换 <, > 为 \lt, \gt，避免被解释为 HTML 代码
                prediction = prediction.replace('<', '\\lt ').replace('>', '\\gt ')
                print(f"[API] Prediction after escape: '{prediction}'")
                self.finished.emit({"success": True, "prediction": prediction})
            else:
                print("[API] No latex found in response")
                self.finished.emit({"success": False, "prediction": None, "error": "No LaTeX found in API response"})
        except requests.exceptions.RequestException as e:
            import traceback
            error_msg = f"Network error: {e}"
            print(f"[API] Exception: {error_msg}")
            traceback.print_exc()
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_msg += f"\nResponse: {e.response.text[:200]}"
                except:
                    pass
            self.finished.emit({"success": False, "prediction": None, "error": error_msg})
        except Exception as e:
            import traceback
            error_msg = f"Unexpected error: {e}"
            print(f"[API] Exception: {error_msg}")
            traceback.print_exc()
            self.finished.emit({"success": False, "prediction": None, "error": error_msg})


class SnipWidget(QMainWindow):
    isSnipping = False

    def __init__(self, parent):
        super().__init__()
        self.parent = parent

        # 初始几何位置，定时器会基于当前屏幕更新
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        else:
            self.setGeometry(0, 0, 1000, 800)

        self.begin = QtCore.QPoint()
        self.end = QtCore.QPoint()

        self.mouse = Controller()

        # 创建并启动定时器
        self.factor = QGuiApplication.primaryScreen().devicePixelRatio()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_geometry_based_on_cursor_position)
        self.timer.start(500)

    def update_geometry_based_on_cursor_position(self):
        if not self.isSnipping:
            return

        # 根据当前屏幕更新 SnipWidget 的几何位置
        mouse_pos = QtGui.QCursor.pos()
        screen = QGuiApplication.screenAt(mouse_pos)
        if screen:
            self.factor = screen.devicePixelRatio()
            screen_geometry = screen.geometry()
            self.setGeometry(screen_geometry)

    def snip(self):
        self.isSnipping = True
        self.setWindowFlags(QtCore.Qt.WindowType.WindowStaysOnTopHint)
        QApplication.setOverrideCursor(QtGui.QCursor(QtCore.Qt.CursorShape.CrossCursor))

        self.show()

    def paintEvent(self, event):
        if self.isSnipping:
            brushColor = (0, 180, 255, 100)
            opacity = 0.3
        else:
            brushColor = (255, 255, 255, 0)
            opacity = 0

        self.setWindowOpacity(opacity)
        qp = QtGui.QPainter(self)
        qp.setPen(QtGui.QPen(QtGui.QColor('black'), 2))
        qp.setBrush(QtGui.QColor(*brushColor))
        qp.drawRect(QtCore.QRect(self.begin, self.end))

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key.Key_Escape.value:
            QApplication.restoreOverrideCursor()
            self.close()
            self.parent.show()
        event.accept()

    def mousePressEvent(self, event):
        self.startPos = self.mouse.position

        self.begin = event.pos()
        self.end = self.begin
        self.update()

    def mouseMoveEvent(self, event):
        self.end = event.pos()
        self.update()

    def mouseReleaseEvent(self, event):
        self.isSnipping = False
        QApplication.restoreOverrideCursor()

        startPos = self.startPos
        endPos = self.mouse.position

        x1 = int(min(startPos[0], endPos[0]))
        y1 = int(min(startPos[1], endPos[1]))
        x2 = int(max(startPos[0], endPos[0]))
        y2 = int(max(startPos[1], endPos[1]))

        self.repaint()
        QApplication.processEvents()
        try:
            img = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=True)
        except Exception as e:
            if sys.platform == "darwin":
                img = ImageGrab.grab(bbox=(x1 // self.factor, y1 // self.factor,
                                           x2 // self.factor, y2 // self.factor), all_screens=True)
            else:
                raise e
        QApplication.processEvents()

        self.close()
        self.begin = QtCore.QPoint()
        self.end = QtCore.QPoint()
        self.parent.returnSnip(img)