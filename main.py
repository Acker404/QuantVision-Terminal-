import sys
import yfinance as yf
import pyqtgraph as pg
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QVBoxLayout, QDockWidget, QListWidget)
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QPicture, QPainter, QColor, QPen, QBrush

# ==========================================
# 客製化 X 軸日期標籤
# ==========================================
class DateAxisItem(pg.AxisItem):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.date_mapping = {}  # 儲存 {索引值: 日期字串} 的字典

    def update_mapping(self, mapping):
        """更新索引與日期的對應關係"""
        self.date_mapping = mapping
        # 強制刷新 X 軸
        self.picture = None
        self.update()

    def tickStrings(self, values, scale, spacing):
        """覆寫此方法：將傳入的 X 軸數值 (整數) 轉換為對應的日期字串"""
        strings = []
        for v in values:
            idx = int(v)
            # 如果索引有對應的日期，就回傳日期，否則回傳空字串
            if idx in self.date_mapping:
                strings.append(self.date_mapping[idx])
            else:
                strings.append("")
        return strings

# ==========================================
# 自訂 K 線圖形物件 (Candlestick Item)
# ==========================================
class CandlestickItem(pg.GraphicsObject):
    def __init__(self, data):
        super().__init__()
        self.data = data  
        self.generatePicture()

    def generatePicture(self):
        self.picture = QPicture()
        p = QPainter(self.picture)
        
        pen_up = QPen(QColor('#ff3333'))
        brush_up = QBrush(QColor('#ff3333'))
        pen_down = QPen(QColor('#00cc00'))
        brush_down = QBrush(QColor('#00cc00'))
        
        w = 0.3
        
        for (t, open_p, close_p, low_p, high_p) in self.data:
            if close_p >= open_p:
                p.setPen(pen_up)
                p.setBrush(brush_up)
            else:
                p.setPen(pen_down)
                p.setBrush(brush_down)
                
            p.drawLine(QPointF(t, low_p), QPointF(t, high_p))
            
            rect_y = min(open_p, close_p)
            rect_h = abs(close_p - open_p)
            if rect_h == 0: 
                rect_h = 0.1
                
            p.drawRect(QRectF(t - w, rect_y, w * 2, rect_h))
            
        p.end()

    def paint(self, p, *args):
        p.drawPicture(0, 0, self.picture)

    def boundingRect(self):
        return QRectF(self.picture.boundingRect())

# ==========================================
# 主視窗
# ==========================================
class QuantVisionTerminal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QuantVision Terminal - Phase 1")
        self.resize(1200, 800)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; }
            QDockWidget { color: #d4d4d4; font-weight: bold; }
            QListWidget { background-color: #252526; color: #d4d4d4; border: none; font-size: 14px; }
            QListWidget::item:selected { background-color: #37373d; }
        """)
        
        self.init_ui()
        self.load_data("2330.TW")

    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        pg.setConfigOptions(antialias=True, background='#1e1e1e', foreground='#d4d4d4')
        
        # --- 修改點：建立圖表時，將底部 X 軸替換為自訂的 DateAxisItem ---
        self.date_axis = DateAxisItem(orientation='bottom')
        self.plot_widget = pg.PlotWidget(title="K 線主圖", axisItems={'bottom': self.date_axis})
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.main_layout.addWidget(self.plot_widget)

        self.left_dock = QDockWidget("自選股清單", self)
        self.left_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        
        self.watchlist = QListWidget()
        self.watchlist.addItems(["2330.TW", "2303.TW", "AAPL", "NVDA"])
        self.watchlist.itemClicked.connect(self.on_watchlist_clicked)
        
        self.left_dock.setWidget(self.watchlist)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.left_dock)

    def on_watchlist_clicked(self, item):
        ticker = item.text()
        self.load_data(ticker)

    def load_data(self, ticker):
        self.plot_widget.setTitle(f"載入中... {ticker}")
        QApplication.processEvents()
        
        try:
            ticker_obj = yf.Ticker(ticker)
            df = ticker_obj.history(period="6mo")
            
            if df.empty:
                self.plot_widget.setTitle(f"無資料: {ticker}")
                return

            # --- 修改點：產生資料的同時，建立整數索引與日期字串的對應表 ---
            data = []
            date_map = {}
            for i in range(len(df)):
                row = df.iloc[i]
                # 將索引轉換為字串形式 (YYYY-MM-DD)
                date_str = df.index[i].strftime('%Y-%m-%d')
                date_map[i] = date_str
                data.append((i, row['Open'], row['Close'], row['Low'], row['High']))
            
            # 將映射表傳給 X 軸
            self.date_axis.update_mapping(date_map)
            
            self.plot_widget.clear()
            candlestick = CandlestickItem(data)
            self.plot_widget.addItem(candlestick)
            self.plot_widget.setTitle(f"K 線主圖 - {ticker}")

        except Exception as e:
            self.plot_widget.setTitle(f"載入失敗: {ticker} ({str(e)})")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = QuantVisionTerminal()
    window.show()
    sys.exit(app.exec())