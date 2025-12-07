import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, 
                               QGraphicsView, QGraphicsPixmapItem, QMessageBox,
                               QLabel, QVBoxLayout, QWidget)
from PySide6.QtGui import QPixmap, QPainter, QColor, QKeyEvent, QFont, QPen, QBrush
from PySide6.QtCore import Qt

class SciFiTyper(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sci-Fi Language Prototyper")
        self.resize(1200, 800)

        # --- CONFIGURATION & SETTINGS ---
        # (Visible at the top for easy adjustment)
        self.font_color = "white"        # Folder name: "black" or "white"
        self.font_style = "normal"       # Folder name: "normal", "bold", etc.
        
        self.base_sprite_size = 128.0    # Native size of the PNG sprites
        self.scale_factor = 0.1          # Font Scale: 20% of native size
        
        # Spacing calculated as percentages of the RENDERED font size
        # Formula: Percentage * (Base Size * Scale Factor)
        self.char_spacing_pct = 0.2      # 20% gap between characters
        self.line_height_pct = 1.5       # 100% gap added between lines (Total height = 200%)

        # --- METRICS CALCULATION ---
        # We calculate the actual pixel values here based on the settings above
        self.rendered_size = self.base_sprite_size * self.scale_factor
        
        # 1. Character Spacing (gap between letters)
        # Logic: 0.20 * (font width * font size/scale)
        self.char_spacing = self.rendered_size * self.char_spacing_pct
        
        # 2. Line Height 
        # UPDATED: Just the percentage * rendered size as requested
        self.line_height = self.rendered_size * self.line_height_pct
        
        # 3. Space Key Width (Monospaced: matches the font size)
        self.space_width = self.rendered_size
        
        # 4. Margins
        self.margin_left = self.rendered_size * 0.25
        # Dynamic top margin: Set to full line_height to ensure breathing room
        # This scales automatically if you change scale_factor
        self.margin_top = self.line_height - self.rendered_size

        # Auto-Populate Text (Leave empty "" to start blank)
        # Uses the Unicode mapping defined below.
        self.initial_text = """スЫスTЭM TEスT"""

        # --- UNICODE MAPPING ---
        # Maps special characters to the internal sprite filenames
        self.unicode_map = {
            "Æ": "a", "ㅔ": "ay", "Э": "uh", "Б": "b", "Ч": "ch", 
            "Д": "d", "Ð": "dh", "E": "e", "И": "ee", "Œ": "er", 
            "Ф": "f", "Г": "g", "Х": "h", "Ы": "i", "⌶": "iy", 
            "Џ": "j", "K": "k", "ㄹ": "l", "M": "m", "Н": "n", 
            "Ѧ": "ng", "オ": "o", "ヲ": "ow", "П": "p", "R": "r", 
            "ス": "s", "Ш": "sh", "T": "t", "Þ": "th", "Ѫ": "u", 
            "Ю": "yu", "У": "oo", "Ȣ": "eu", "V": "v", "◸": "w", 
            "Ꙗ": "y", "Z": "z", "Ж": "zh", 
            "〇": "0", "1": "1", "2": "2", "三": "3", "4": "4", 
            "五": "5", "六": "6", "7": "7", "八": "8", "九": "9"
        }

        # --- UI Setup ---
        # We need a layout to hold the view and a status label
        container = QWidget()
        layout = QVBoxLayout(container)
        self.setCentralWidget(container)

        # 1. The Scene & View
        self.scene = QGraphicsScene()
        
        # FIX: We removed the massive setSceneRect(0, 0, 2000, 5000).
        # Instead, we add an invisible 1x1 pixel anchor at (0,0).
        # This forces the scene to recognize (0,0) as the origin without
        # forcing a huge scrollable area, allowing margins to render correctly.
        self.scene.addRect(0, 0, 1, 1, QPen(Qt.NoPen), QBrush(Qt.NoBrush))
        
        # Set background based on font color (High Contrast)
        if self.font_color == "black":
            self.scene.setBackgroundBrush(Qt.white)
        else:
            self.scene.setBackgroundBrush(Qt.black)
        
        self.view = QGraphicsView(self.scene)
        self.view.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.view.setRenderHint(QPainter.Antialiasing)
        
        # CRITICAL FIX: Prevent the View from stealing keyboard focus.
        # This ensures the Main Window receives all typing events.
        self.view.setFocusPolicy(Qt.NoFocus)
        
        layout.addWidget(self.view)

        # 2. Status Label (To show the current "Shift Code")
        self.status_label = QLabel("Ready. Type normally or hold SHIFT to enter codes.")
        self.status_label.setFont(QFont("Arial", 12))
        self.status_label.setStyleSheet("color: #555; padding: 5px;")
        layout.addWidget(self.status_label)

        # --- State Tracking ---
        # Initialize cursor with margins so text isn't flush with the window edge
        self.cursor_x = self.margin_left
        self.cursor_y = self.margin_top
        
        self.typed_items = [] # History for backspace
        
        # --- Input Buffering ---
        self.shift_buffer = "" # Stores chars typed while Shift is held

        # --- Resources ---
        # The official ordered list of filenames
        self.valid_keys = (
            "a", "ay", "uh", "b", "ch", "d", "dh", "e", "ee", "er", 
            "f", "g", "h", "i", "iy", "j", "k", "l", "m", "n", 
            "ng", "o", "ow", "p", "r", "s", "sh", "t", "th", "u", 
            "yu", "oo", "eu", "v", "w", "y", "z", "zh", "0", "1", 
            "2", "3", "4", "5", "6", "7", "8", "9"
        )
        
        self.sprite_map = {}
        self.load_sprites()

        # --- Auto Populate ---
        if self.initial_text:
            self.populate_text(self.initial_text)

    def load_sprites(self):
        """
        Loads images based on self.valid_keys.
        If a file is missing, generates a dummy block so the app still runs.
        """
        # More robust pathing: looks for 'color/style' folder in the same dir as this script
        base_path = os.path.dirname(os.path.abspath(__file__))
        
        # Use the configured font_color and font_style variables for the folder path
        # Example: ./black/normal/a.png
        assets_dir = os.path.join(base_path, self.font_color, self.font_style)
        
        for key_name in self.valid_keys:
            # Try to load real file
            filepath = os.path.join(assets_dir, f"{key_name}.png")
            
            if os.path.exists(filepath):
                self.sprite_map[key_name] = QPixmap(filepath)
            else:
                # Fallback: Generate a dummy block with the text
                self.sprite_map[key_name] = self._generate_dummy(key_name)

    def _generate_dummy(self, text):
        """Creates a placeholder square with text."""
        pixmap = QPixmap(50, 50)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        
        # Distinct color for numbers vs letters for visual flair
        color = QColor("#3357FF") if text.isdigit() else QColor("#FF5733")
        
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(0, 0, 50, 50, 8, 8)
        painter.setPen(Qt.white)
        painter.setFont(QFont("Arial", 14, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, text)
        painter.end()
        return pixmap

    def populate_text(self, text):
        """Parses a string of unicode characters and adds sprites."""
        for char in text:
            if char == ' ':
                self._add_space()
            elif char == '\n':
                self._add_newline()
            elif char in self.unicode_map:
                # Map the unicode character to our sprite key (e.g. 'Æ' -> 'a')
                sprite_key = self.unicode_map[char]
                self._add_sprite(sprite_key)
            else:
                # Optional: handle unknown chars or map ASCII directly if needed
                # For now, we only map if it's explicitly in the map
                pass

    def _add_space(self):
        """Moves cursor forward by space_width."""
        self.cursor_x += self.space_width

    def _add_newline(self):
        """Resets x to margin and advances y by line_height."""
        self.cursor_x = self.margin_left
        self.cursor_y += self.line_height

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        text = event.text().lower() # Normalize to lowercase
        modifiers = event.modifiers()

        # 1. Handle Navigation/Editing (Always active)
        if key == Qt.Key_Space:
            self.cursor_x += self.space_width
            return
        elif key in (Qt.Key_Enter, Qt.Key_Return):
            # Reset to left margin, not 0
            self.cursor_x = self.margin_left
            self.cursor_y += self.line_height
            return
        elif key == Qt.Key_Backspace:
            self._handle_backspace()
            return

        # 2. SHIFT MODE: Buffering
        if modifiers & Qt.ShiftModifier:
            # Don't buffer the Shift key itself, only printable chars
            if key != Qt.Key_Shift and text:
                self.shift_buffer += text
                self.status_label.setText(f"Compose Mode: [ {self.shift_buffer} ]")
            return

        # 3. NORMAL MODE: Direct Mapping
        # Only process if we aren't holding shift
        if text in self.sprite_map:
            self._add_sprite(text)
        else:
            # Maybe it's a number key? (event.text() might vary)
            if text in self.sprite_map:
                self._add_sprite(text)

    def keyReleaseEvent(self, event: QKeyEvent):
        """
        Detects when SHIFT is released to process the buffer.
        """
        if event.key() == Qt.Key_Shift:
            if self.shift_buffer:
                # Process the buffer
                code = self.shift_buffer
                if code in self.sprite_map:
                    self._add_sprite(code)
                    self.status_label.setText(f"Added: {code}")
                else:
                    self.status_label.setText(f"Unknown code: {code}")
                
                # Clear buffer
                self.shift_buffer = ""
            else:
                self.status_label.setText("Ready.")

        super().keyReleaseEvent(event)

    def _add_sprite(self, key_name):
        """Places the sprite on the canvas."""
        if key_name not in self.sprite_map:
            return

        original_pixmap = self.sprite_map[key_name]
        
        # HIGH QUALITY SCALING:
        # Instead of relying on the item.setScale() which happens at render time,
        # we resize the actual pixel data using Qt's high-quality filtering.
        # This eliminates jagged edges when downscaling significantly.
        target_w = int(original_pixmap.width() * self.scale_factor)
        target_h = int(original_pixmap.height() * self.scale_factor)
        
        scaled_pixmap = original_pixmap.scaled(
            target_w, target_h,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        item = QGraphicsPixmapItem(scaled_pixmap)
        
        # We no longer need item.setScale() or setTransformationMode() 
        # because the image itself is now the perfect size.
        item.setPos(self.cursor_x, self.cursor_y)
        
        self.scene.addItem(item)
        self.typed_items.append(item)

        # Advance cursor using the float calculation to maintain precise spacing
        # (Using the integer width of the new pixmap might cause slight drift)
        advance_width = original_pixmap.width() * self.scale_factor
        self.cursor_x += advance_width + self.char_spacing

    def _handle_backspace(self):
        if not self.typed_items:
            # Handle deleting "spaces" (movement without items)
            if self.cursor_x > self.margin_left:
                self.cursor_x = max(self.margin_left, self.cursor_x - self.space_width)
            return

        last_item = self.typed_items.pop()
        self.cursor_x = last_item.x()
        self.cursor_y = last_item.y()
        self.scene.removeItem(last_item)
        self.status_label.setText("Backspace")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SciFiTyper()
    window.show()
    sys.exit(app.exec())