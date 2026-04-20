#!/usr/bin/env python3
"""
Main entry point: Launches the formula recognition desktop application.
Depends on API interface for recognition.
"""
import sys
import os
import atexit
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtNetwork import QLocalSocket, QLocalServer
from PyQt6.QtCore import QByteArray, QDataStream, QIODevice, Qt

from gui import App
from config import API_CONFIG

APP_UNIQUE_NAME = "FormulaRecognitionApp_v1"

def activate_existing_instance():
    """Try to connect to existing instance and send activation command"""
    socket = QLocalSocket()
    socket.connectToServer(APP_UNIQUE_NAME)
    if socket.waitForConnected(1000):  # Wait 1 second for connection
        # Send activation command
        data = QByteArray()
        stream = QDataStream(data, QIODevice.OpenModeFlag.WriteOnly)
        stream.writeQString("activate")
        socket.write(data)
        socket.waitForBytesWritten(1000)
        socket.disconnectFromServer()
        return True
    return False

def main():
    # Set environment variable to avoid sandbox issues (non-Windows systems)
    if os.name != 'nt':
        os.environ['QTWEBENGINE_DISABLE_SANDBOX'] = '1'
    
    # Optimize WebEngine startup by sharing OpenGL contexts
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
    
    app = QApplication(sys.argv)
    
    # Single instance check using QLocalServer
    server = QLocalServer()
    
    # Try to activate existing instance first
    if activate_existing_instance():
        print("Another instance is already running. Activating it...")
        # Show notification message
        msg = QMessageBox()
        msg.setWindowTitle("Formula Recognition")
        msg.setText("Application is already running.\nCheck the system tray or taskbar.")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.exec()
        sys.exit(0)
    
    # Create server for future instances
    if not server.listen(APP_UNIQUE_NAME):
        # This should not happen if activate_existing_instance returned False
        print("Failed to create single instance server. Continuing anyway...")
    else:
        # Cleanup server on exit
        def cleanup():
            server.close()
            server.removeServer(APP_UNIQUE_NAME)
        atexit.register(cleanup)
    
    # Handle activation requests from other instances
    def handle_connection():
        while server.hasPendingConnections():
            socket = server.nextPendingConnection()
            if socket.waitForReadyRead(1000):
                data = socket.readAll()
                stream = QDataStream(data, QIODevice.OpenModeFlag.ReadOnly)
                command = stream.readQString()
                if command == "activate":
                    # Activate main window
                    if hasattr(app, 'main_window') and app.main_window:
                        app.main_window.show()
                        app.main_window.raise_()
                        app.main_window.activateWindow()
            socket.disconnectFromServer()
    
    server.newConnection.connect(handle_connection)
    
    # Set application not to quit when last window is closed (controlled by tray icon)
    app.setQuitOnLastWindowClosed(False)
    
    # Create main window
    ex = App(API_CONFIG)
    app.main_window = ex  # Store reference for activation
    
    sys.exit(app.exec())

if __name__ == '__main__':
    main()