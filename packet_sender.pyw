import sys
import serial
import threading
import time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QTextEdit, QLineEdit, QPushButton, QLabel, 
                             QComboBox, QGroupBox, QGridLayout, QMessageBox, QScrollArea,
                             QFrame, QSplitter, QSizePolicy, QTableWidget, QTableWidgetItem,
                             QListWidget, QListWidgetItem, QInputDialog, QHeaderView)
from PyQt5.QtCore import QThread, pyqtSignal, QTimer, Qt
from PyQt5.QtGui import QFont, QTextCursor, QPalette, QColor, QIcon, QPixmap

class ModernButton(QPushButton):
    """Modern styled button"""
    def __init__(self, text, color="#2196F3", hover_color="#1976D2"):
        super().__init__(text)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                border: none;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
                transform: translateY(-1px);
            }}
            QPushButton:pressed {{
                background-color: #0D47A1;
                transform: translateY(0px);
            }}
        """)

class ModernComboBox(QComboBox):
    """Modern styled combobox"""
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QComboBox {
                border: 2px solid #424242;
                border-radius: 5px;
                padding: 8px;
                background: #2D2D2D;
                color: #E0E0E0;
                font-size: 12px;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #E0E0E0;
            }
            QComboBox QAbstractItemView {
                border: 2px solid #424242;
                background: #2D2D2D;
                color: #E0E0E0;
                selection-background-color: #2196F3;
            }
        """)

class ModernLineEdit(QLineEdit):
    """Modern styled line edit"""
    def __init__(self, placeholder=""):
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setStyleSheet("""
            QLineEdit {
                border: 2px solid #424242;
                border-radius: 5px;
                padding: 10px;
                background: #2D2D2D;
                color: #E0E0E0;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 2px solid #2196F3;
            }
            QLineEdit::placeholder {
                color: #888888;
            }
        """)

class ModernTextEdit(QTextEdit):
    """Modern styled text edit"""
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QTextEdit {
                border: 2px solid #424242;
                border-radius: 5px;
                background: #1E1E1E;
                color: #E0E0E0;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 11px;
                padding: 10px;
            }
        """)

class SerialThread(QThread):
    """Serial communication thread"""
    data_received = pyqtSignal(str)
    connection_status = pyqtSignal(bool, str)
    
    def __init__(self, port='COM1', baudrate=9600):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        
    def connect_serial(self):
        """Connect to serial port"""
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            self.connection_status.emit(True, f"✅ {self.port} bağlandı ({self.baudrate} baud)")
            return True
        except serial.SerialException as e:
            self.connection_status.emit(False, f"❌ {self.port} bağlanamadı: {e}")
            return False
    
    def disconnect_serial(self):
        """Disconnect from serial port"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            self.connection_status.emit(False, "🔌 Bağlantı kapatıldı")
    
    def send_data(self, data):
        """Send data to serial port"""
        try:
            if self.ser and self.ser.is_open:
                # Check if data is binary format (b'...')
                if data.startswith("b'") and data.endswith("'"):
                    try:
                        binary_data = eval(data)
                        self.ser.write(binary_data)
                        self.data_received.emit(f"📤 Gönderilen (binary): {binary_data.hex()}")
                        return True
                    except Exception as e:
                        self.data_received.emit(f"❌ Binary data hatası: {e}")
                        return False
                else:
                    # Normal text message
                    if not data.endswith('\n'):
                        data += '\n'
                    self.ser.write(data.encode('utf-8'))
                    self.data_received.emit(f"📤 Gönderilen: {data.strip()}")
                    return True
        except Exception as e:
            self.data_received.emit(f"❌ Gönderme hatası: {e}")
        return False
    
    def run(self):
        """Main thread loop for reading data"""
        if not self.connect_serial():
            return
            
        self.running = True
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    incoming = self.ser.read(self.ser.in_waiting)
                    hex_data = incoming.hex()
                    self.data_received.emit(f"📥 Gelen (hex): {hex_data}")
                    try:
                        text = incoming.decode('utf-8', errors='ignore').strip()
                        if text:
                            self.data_received.emit(f"📥 Gelen (text): {text}")
                    except:
                        pass
                        
                time.sleep(0.0001)
            except Exception as e:
                self.data_received.emit(f"❌ Okuma hatası: {e}")
                break
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        self.disconnect_serial()

class PacketSenderGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.serial_thread = None
        self.packet_bytes = []  # Paket byte'larını tutacak liste
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("📦 Paket Gönderici")
        self.setGeometry(100, 100, 1200, 800)
        
        # Set window icon and style
        self.setWindowIcon(self.style().standardIcon(self.style().SP_ComputerIcon))
        
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        self.create_header(layout)
        
        # Connection panel
        self.create_connection_panel(layout)
        
        # Main content area
        self.create_main_content(layout)
        
        # Status bar
        self.statusBar().setStyleSheet("""
            QStatusBar {
                background: #2D2D2D;
                color: #E0E0E0;
                padding: 5px;
                border-top: 1px solid #424242;
            }
        """)
        self.statusBar().showMessage("🚀 Hazır - Bağlantı bekleniyor...")
        
        # Apply modern theme
        self.apply_modern_theme()
        
    def create_header(self, layout):
        """Create application header"""
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
                border-radius: 10px;
                padding: 20px;
            }
        """)
        header_layout = QHBoxLayout(header_frame)
        
        # Title
        title_label = QLabel("📦 Paket Gönderici")
        title_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 24px;
                font-weight: bold;
                padding: 10px;
            }
        """)
        
        # Subtitle
        subtitle_label = QLabel("Byte Paketleri Oluştur ve Gönder")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 0.8);
                font-size: 14px;
                padding: 10px;
            }
        """)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(subtitle_label)
        
        layout.addWidget(header_frame)
        
    def create_connection_panel(self, layout):
        """Create connection control panel"""
        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background: #2D2D2D;
                border: 2px solid #424242;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        panel_layout = QGridLayout(panel)
        panel_layout.setSpacing(15)
        
        # Port selection
        port_label = QLabel("🔗 Port:")
        port_label.setStyleSheet("font-weight: bold; color: #E0E0E0; font-size: 12px;")
        self.port_combo = ModernComboBox()
        self.port_combo.addItems([f"COM{i}" for i in range(1, 17)])
        self.port_combo.setCurrentText("COM1")
        
        # Baudrate selection
        baud_label = QLabel("⚡ Baud Rate:")
        baud_label.setStyleSheet("font-weight: bold; color: #E0E0E0; font-size: 12px;")
        self.baud_combo = ModernComboBox()
        self.baud_combo.addItems(['9600', '19200', '38400', '57600', '115200'])
        self.baud_combo.setCurrentText('9600')
        
        # Connect button
        self.connect_btn = ModernButton("🔌 Bağlan", "#4CAF50", "#45A049")
        self.connect_btn.clicked.connect(self.toggle_connection)
        
        # Clear button
        self.clear_btn = ModernButton("🗑️ Temizle", "#FF5722", "#E64A19")
        self.clear_btn.clicked.connect(self.clear_display)
        
        # Layout
        panel_layout.addWidget(port_label, 0, 0)
        panel_layout.addWidget(self.port_combo, 0, 1)
        panel_layout.addWidget(baud_label, 0, 2)
        panel_layout.addWidget(self.baud_combo, 0, 3)
        panel_layout.addWidget(self.connect_btn, 0, 4)
        panel_layout.addWidget(self.clear_btn, 0, 5)
        
        layout.addWidget(panel)
        
    def create_main_content(self, layout):
        """Create main content area"""
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel: Packet builder
        packet_panel = self.create_packet_panel()
        splitter.addWidget(packet_panel)
        
        # Right panel: Data display
        display_panel = self.create_display_panel()
        splitter.addWidget(display_panel)
        
        # Set splitter proportions
        splitter.setSizes([600, 600])
        
        layout.addWidget(splitter)
        
    def create_packet_panel(self):
        """Create packet builder panel"""
        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background: #2D2D2D;
                border: 2px solid #424242;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        layout = QVBoxLayout(panel)
        
        # Panel header
        header = QLabel("🔧 Paket Oluşturucu")
        header.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #E0E0E0;
                padding: 5px;
                border-bottom: 2px solid #424242;
            }
        """)
        layout.addWidget(header)
        
        # Byte input section
        input_group = QGroupBox("Byte Ekle")
        input_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #E0E0E0;
                background: #232323;
                border: 2px solid #424242;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                color: #E0E0E0;
            }
        """)
        input_layout = QHBoxLayout(input_group)
        
        self.byte_input = ModernLineEdit("Byte değeri (örn: AA, 0xFF, 255)")
        self.byte_input.returnPressed.connect(self.add_byte)
        
        add_btn = ModernButton("➕ Ekle", "#4CAF50", "#45A049")
        add_btn.clicked.connect(self.add_byte)
        
        input_layout.addWidget(self.byte_input)
        input_layout.addWidget(add_btn)
        layout.addWidget(input_group)
        
        # Packet list section
        list_group = QGroupBox("Paket Byte'ları")
        list_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #E0E0E0;
                background: #232323;
                border: 2px solid #424242;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                color: #E0E0E0;
            }
        """)
        list_layout = QVBoxLayout(list_group)
        
        # Packet list
        self.packet_list = QListWidget()
        self.packet_list.setStyleSheet("""
            QListWidget {
                background: #1E1E1E;
                color: #E0E0E0;
                border: 1px solid #424242;
                border-radius: 5px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #424242;
            }
            QListWidget::item:selected {
                background: #2196F3;
            }
        """)
        self.packet_list.setMinimumHeight(200)
        list_layout.addWidget(self.packet_list)
        
        # Packet list buttons
        list_btn_layout = QHBoxLayout()
        
        edit_btn = ModernButton("✏️ Düzenle", "#FF9800", "#F57C00")
        edit_btn.clicked.connect(self.edit_byte)
        
        remove_btn = ModernButton("🗑️ Çıkar", "#F44336", "#D32F2F")
        remove_btn.clicked.connect(self.remove_byte)
        
        clear_btn = ModernButton("🧹 Temizle", "#9E9E9E", "#757575")
        clear_btn.clicked.connect(self.clear_packet)
        
        list_btn_layout.addWidget(edit_btn)
        list_btn_layout.addWidget(remove_btn)
        list_btn_layout.addWidget(clear_btn)
        list_layout.addLayout(list_btn_layout)
        
        layout.addWidget(list_group)
        
        # Packet preview section
        preview_group = QGroupBox("Paket Önizleme")
        preview_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #E0E0E0;
                background: #232323;
                border: 2px solid #424242;
                border-radius: 10px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                color: #E0E0E0;
            }
        """)
        preview_layout = QVBoxLayout(preview_group)
        
        self.packet_preview = ModernTextEdit()
        self.packet_preview.setMaximumHeight(100)
        self.packet_preview.setReadOnly(True)
        preview_layout.addWidget(self.packet_preview)
        
        # Send button
        send_btn = ModernButton("📤 Paketi Gönder", "#2196F3", "#1976D2")
        send_btn.setMinimumHeight(50)
        send_btn.clicked.connect(self.send_packet)
        preview_layout.addWidget(send_btn)
        
        layout.addWidget(preview_group)
        
        return panel
        
    def create_display_panel(self):
        """Create data display panel"""
        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background: #2D2D2D;
                border: 2px solid #424242;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        layout = QVBoxLayout(panel)
        
        # Panel header
        header = QLabel("📊 Veri Monitörü")
        header.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #E0E0E0;
                padding: 5px;
                border-bottom: 2px solid #424242;
            }
        """)
        layout.addWidget(header)
        
        self.data_display = ModernTextEdit()
        self.data_display.setFont(QFont("Consolas", 10))
        layout.addWidget(self.data_display)
        
        return panel
        
    def apply_modern_theme(self):
        """Apply modern theme to the application"""
        self.setStyleSheet("""
            QMainWindow {
                background: #1E1E1E;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #424242;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #E0E0E0;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #E0E0E0;
            }
            QSplitter::handle {
                background: #424242;
            }
            QSplitter::handle:horizontal {
                width: 2px;
            }
            QSplitter::handle:vertical {
                height: 2px;
            }
        """)
        
    def toggle_connection(self):
        """Toggle serial connection"""
        if self.serial_thread and self.serial_thread.running:
            self.disconnect_serial()
        else:
            self.connect_serial()
            
    def connect_serial(self):
        """Connect to serial port"""
        port = self.port_combo.currentText()
        baudrate = int(self.baud_combo.currentText())
        
        self.serial_thread = SerialThread(port, baudrate)
        self.serial_thread.data_received.connect(self.update_display)
        self.serial_thread.connection_status.connect(self.update_connection_status)
        self.serial_thread.start()
        
        self.connect_btn.setText("🔌 Bağlantıyı Kes")
        self.connect_btn.setStyleSheet("""
            QPushButton {
                background-color: #F44336;
                border: none;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #D32F2F;
                transform: translateY(-1px);
            }
            QPushButton:pressed {
                background-color: #B71C1C;
                transform: translateY(0px);
            }
        """)
        self.statusBar().showMessage(f"🔄 {port} bağlantısı kuruluyor...")
        
    def disconnect_serial(self):
        """Disconnect from serial port"""
        if self.serial_thread:
            self.serial_thread.stop()
            self.serial_thread.wait()
            self.serial_thread = None
            
        self.connect_btn.setText("🔌 Bağlan")
        self.connect_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                border: none;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #45A049;
                transform: translateY(-1px);
            }
            QPushButton:pressed {
                background-color: #2E7D32;
                transform: translateY(0px);
            }
        """)
        self.statusBar().showMessage("🔌 Bağlantı kesildi")
        
    def add_byte(self):
        """Add a byte to the packet"""
        byte_text = self.byte_input.text().strip()
        if not byte_text:
            return
            
        try:
            # Parse byte value
            if byte_text.startswith('0x'):
                byte_value = int(byte_text, 16)
            elif byte_text.startswith('0b'):
                byte_value = int(byte_text, 2)
            else:
                byte_value = int(byte_text, 16) if byte_text.isupper() else int(byte_text)
                
            if 0 <= byte_value <= 255:
                self.packet_bytes.append(byte_value)
                self.update_packet_list()
                self.update_packet_preview()
                self.byte_input.clear()
            else:
                QMessageBox.warning(self, "⚠️ Hata", "Byte değeri 0-255 arasında olmalıdır!")
        except ValueError:
            QMessageBox.warning(self, "⚠️ Hata", "Geçersiz byte değeri! Örnek: AA, 0xFF, 255")
            
    def edit_byte(self):
        """Edit selected byte"""
        current_row = self.packet_list.currentRow()
        if current_row < 0 or current_row >= len(self.packet_bytes):
            QMessageBox.warning(self, "⚠️ Uyarı", "Düzenlenecek byte seçin!")
            return
            
        old_value = self.packet_bytes[current_row]
        new_value, ok = QInputDialog.getText(
            self, "Byte Düzenle", 
            f"Yeni değer (mevcut: 0x{old_value:02X}):",
            text=f"0x{old_value:02X}"
        )
        
        if ok and new_value:
            try:
                if new_value.startswith('0x'):
                    byte_value = int(new_value, 16)
                elif new_value.startswith('0b'):
                    byte_value = int(new_value, 2)
                else:
                    byte_value = int(new_value, 16) if new_value.isupper() else int(new_value)
                    
                if 0 <= byte_value <= 255:
                    self.packet_bytes[current_row] = byte_value
                    self.update_packet_list()
                    self.update_packet_preview()
                else:
                    QMessageBox.warning(self, "⚠️ Hata", "Byte değeri 0-255 arasında olmalıdır!")
            except ValueError:
                QMessageBox.warning(self, "⚠️ Hata", "Geçersiz byte değeri!")
                
    def remove_byte(self):
        """Remove selected byte"""
        current_row = self.packet_list.currentRow()
        if current_row < 0 or current_row >= len(self.packet_bytes):
            QMessageBox.warning(self, "⚠️ Uyarı", "Çıkarılacak byte seçin!")
            return
            
        del self.packet_bytes[current_row]
        self.update_packet_list()
        self.update_packet_preview()
        
    def clear_packet(self):
        """Clear all bytes from packet"""
        self.packet_bytes.clear()
        self.update_packet_list()
        self.update_packet_preview()
        
    def update_packet_list(self):
        """Update the packet list display"""
        self.packet_list.clear()
        for i, byte_value in enumerate(self.packet_bytes):
            item = QListWidgetItem(f"[{i:02d}] 0x{byte_value:02X} ({byte_value:03d})")
            self.packet_list.addItem(item)
            
    def update_packet_preview(self):
        """Update the packet preview"""
        if not self.packet_bytes:
            self.packet_preview.setText("Paket boş")
            return
            
        # Create binary representation
        binary_data = bytes(self.packet_bytes)
        hex_str = binary_data.hex().upper()
        
        # Format hex string with spaces
        formatted_hex = ' '.join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
        
        preview_text = f"Binary: {binary_data}\n"
        preview_text += f"Hex: {formatted_hex}\n"
        preview_text += f"Length: {len(self.packet_bytes)} bytes"
        
        self.packet_preview.setText(preview_text)
        
    def send_packet(self):
        """Send the current packet"""
        if not self.packet_bytes:
            QMessageBox.warning(self, "⚠️ Uyarı", "Gönderilecek paket boş!")
            return
            
        if not self.serial_thread or not self.serial_thread.running:
            QMessageBox.warning(self, "⚠️ Uyarı", "Önce serial porta bağlanın!")
            return
            
        # Create binary data
        binary_data = bytes(self.packet_bytes)
        
        # Convert to binary string format
        hex_str = binary_data.hex()
        binary_str = "b'" + ''.join([f'\\x{hex_str[i:i+2]}' for i in range(0, len(hex_str), 2)]) + "'"
        
        # Send the packet
        self.serial_thread.send_data(binary_str)
        
    def update_display(self, message):
        """Update the data display"""
        self.data_display.append(message)
        # Auto-scroll to bottom
        cursor = self.data_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.data_display.setTextCursor(cursor)
        
    def update_connection_status(self, connected, message):
        """Update connection status"""
        self.update_display(message)
        if connected:
            self.statusBar().showMessage("✅ Bağlandı")
        else:
            self.statusBar().showMessage("❌ Bağlantı kesildi")
            
    def clear_display(self):
        """Clear the data display"""
        self.data_display.clear()
        
    def closeEvent(self, event):
        """Handle application close event"""
        if self.serial_thread:
            self.disconnect_serial()
        event.accept()

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Packet Sender")
    app.setApplicationVersion("1.0")
    
    window = PacketSenderGUI()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
