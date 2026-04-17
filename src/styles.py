def get_qss_theme(theme="dark"):
    if theme == "dark":
        return """
        QMainWindow {
            background-color: #0f111a;
        }
        QWidget {
            color: #e0e0e0;
            font-family: 'Segoe UI', sans-serif;
            font-size: 13px;
        }
        QGroupBox {
            border: 2px solid #1a1e2e;
            border-radius: 10px;
            margin-top: 15px;
            padding-top: 15px;
            font-weight: bold;
            color: #3D84C6;
            background-color: #161925;
        }
        QPushButton {
            background-color: #1a1e2e;
            border: 1px solid #3D84C6;
            border-radius: 5px;
            padding: 8px 15px;
            color: #3D84C6;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #3D84C6;
            color: #0f111a;
        }
        QPushButton:disabled {
            border-color: #444;
            color: #666;
            background-color: #111;
        }
        QTextEdit, QSpinBox, QComboBox {
            background-color: #0a0c14;
            border: 1px solid #1a1e2e;
            border-radius: 4px;
            padding: 5px;
            color: #fff;
        }
        QTextEdit:focus, QSpinBox:focus, QComboBox:focus {
            border-color: #3D84C6;
        }
        QLabel {
            color: #888;
        }
        #status_label {
            color: #3D84C6;
            font-size: 14px;
            font-weight: bold;
        }
        #window_title {
            font-size: 24px;
            font-weight: bold;
            color: #fff;
            margin-bottom: 10px;
        }
        #splash_text {
            color: #FFFF00;
            font-size: 18px;
            font-weight: bold;
            font-family: 'Comic Sans MS', sans-serif;
        }
        QProgressBar#splash_progress {
            border: 2px solid #1a1e2e;
            border-radius: 5px;
            text-align: center;
            background-color: #050505;
        }
        QProgressBar#splash_progress::chunk {
            background-color: #3D84C6;
        }
        """
    else:
        return """
        QMainWindow {
            background-color: #f5f7fa;
        }
        QWidget {
            color: #2c3e50;
        }
        QGroupBox {
            border: 1px solid #dcdde1;
            border-radius: 8px;
            background-color: #ffffff;
        }
        QPushButton {
            background-color: #3D84C6;
            color: white;
            border-radius: 5px;
            padding: 8px;
        }
        """
