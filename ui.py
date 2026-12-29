import math
import os
import sys
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, QThread, QTimer, QPoint, QRectF, pyqtSignal
from PyQt6.QtGui import (
    QPixmap,
    QPainter,
    QPainterPath,
    QColor,
    QPen,
    QFont,
    QTextDocument,
    QTextOption,
    QConicalGradient,
)
from brain import processar_mensagem

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AVATAR_PATH = os.path.join(BASE_DIR, "capri.png")

ROXO_BORDA = QColor("#9D4EDD")
ROXO_CLARO = QColor("#C77DFF")
ROXO_BRILHO = QColor("#E0AAFF")
ROXO_TEXTO = QColor("#F3E8FF")


class BrainThread(QThread):
    """Roda o processamento do Ollama em segundo plano para não travar a janela."""
    resposta_pronta = pyqtSignal(str)

    def __init__(self, mensagem_usuario: str):
        super().__init__()
        self.mensagem_usuario = mensagem_usuario

    def run(self):
        resposta = processar_mensagem(self.mensagem_usuario)
        self.resposta_pronta.emit(resposta)


class BalaoQuadrinho(QWidget):
    """Balão de fala em quadrinho roxo com ajuste exato de altura e luz girando."""

    def __init__(self, texto: str = "Link neural ativo. O que vamos rodar hoje?", parent=None):
        super().__init__(parent)
        self.texto = texto
        self.pensando = False
        self.angulo_luz = 0.0
        self.altura_seta = 14
        self.margem = 4
        self.pad_x = 14
        self.pad_y = 12
        self.folga_extra_baixo = 6  # garante que a última linha nunca encoste na borda/seta

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self.timer_luz = QTimer(self)
        self.timer_luz.setInterval(25)  # ~40 FPS
        self.timer_luz.timeout.connect(self._avancar_luz)

        self._recalcular_altura()

    def _fonte_atual(self) -> QFont:
        fonte = QFont("Consolas", 11)
        if self.pensando:
            fonte.setBold(True)
        return fonte

    def _criar_documento(self, largura_texto: float) -> QTextDocument:
        doc = QTextDocument()
        doc.setDocumentMargin(0)
        doc.setDefaultFont(self._fonte_atual())

        opcao = QTextOption()
        opcao.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        doc.setDefaultTextOption(opcao)

        doc.setPlainText(self.texto)
        doc.setTextWidth(max(80.0, largura_texto))
        return doc

    def _recalcular_altura(self):
        largura_widget = self.width() if self.width() > 50 else 280
        largura_util = largura_widget - (self.margem + self.pad_x) * 2
        doc = self._criar_documento(largura_util)

        altura_texto = math.ceil(doc.size().height())
        altura_total = max(
            62,
            altura_texto
            + self.pad_y * 2
            + self.folga_extra_baixo
            + self.margem * 2
            + self.altura_seta,
        )
        if self.height() != altura_total:
            self.setFixedHeight(altura_total)
            self.updateGeometry()

    def _avancar_luz(self):
        self.angulo_luz = (self.angulo_luz + 6.5) % 360.0
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._recalcular_altura()

    def set_texto(self, texto: str, pensando: bool = False):
        self.texto = texto.strip()
        self.pensando = pensando

        if pensando:
            if not self.timer_luz.isActive():
                self.timer_luz.start()
        else:
            self.timer_luz.stop()
            self.angulo_luz = 0.0

        self._recalcular_altura()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect_caixa = QRectF(
            self.margem,
            self.margem,
            self.width() - self.margem * 2,
            self.height() - self.margem * 2 - self.altura_seta,
        )

        # Seta apontando para o centro/esquerda em direção à cabeça da Capri
        base_x = rect_caixa.center().x() - 28
        base_x = max(rect_caixa.left() + 20, min(base_x, rect_caixa.right() - 48))
        ponta_x = base_x + 8
        base_y = rect_caixa.bottom() - 1

        caminho = QPainterPath()
        caminho.addRoundedRect(rect_caixa, 14, 14)

        seta = QPainterPath()
        seta.moveTo(base_x, base_y)
        seta.lineTo(ponta_x, rect_caixa.bottom() + self.altura_seta - 2)
        seta.lineTo(base_x + 22, base_y)
        seta.closeSubpath()

        unido = caminho.united(seta)

        cor_fundo = QColor(20, 10, 32, 240) if self.pensando else QColor(14, 10, 24, 235)
        cor_texto = ROXO_BRILHO if self.pensando else ROXO_TEXTO

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(cor_fundo)
        painter.drawPath(unido)

        if self.pensando:
            centro = unido.boundingRect().center()
            grad = QConicalGradient(centro, -self.angulo_luz)
            grad.setColorAt(0.00, ROXO_BORDA)
            grad.setColorAt(0.14, ROXO_CLARO)
            grad.setColorAt(0.24, QColor("#FFFFFF"))
            grad.setColorAt(0.36, ROXO_BORDA)
            grad.setColorAt(0.70, QColor(157, 78, 221, 55))
            grad.setColorAt(1.00, ROXO_BORDA)

            # Halo suave atrás da borda giratória
            pen_glow = QPen(grad, 6)
            pen_glow.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.save()
            painter.setOpacity(0.35)
            painter.setPen(pen_glow)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(unido)
            painter.restore()

            # Borda nítida com o feixe roxo rodando
            pen_borda = QPen(grad, 2.5)
            pen_borda.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen_borda)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(unido)
        else:
            pen_fixa = QPen(ROXO_BORDA, 2)
            pen_fixa.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen_fixa)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(unido)

        # Renderiza o texto com o mesmo documento usado no cálculo de altura
        rect_texto = rect_caixa.adjusted(
            self.pad_x,
            self.pad_y,
            -self.pad_x,
            -(self.pad_y + self.folga_extra_baixo),
        )
        doc = self._criar_documento(rect_texto.width())

        painter.save()
        painter.translate(rect_texto.topLeft())
        painter.setPen(cor_texto)
        doc.drawContents(painter)
        painter.restore()


class AvatarLabel(QLabel):
    """Avatar arrastável com clique duplo para encerrar."""
    arrastar_iniciado = pyqtSignal(QPoint)
    arrastar_movido = pyqtSignal(QPoint)
    fechar_solicitado = pyqtSignal()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.arrastar_iniciado.emit(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.arrastar_movido.emit(event.globalPosition().toPoint())
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.fechar_solicitado.emit()
            event.accept()


class CapriUI(QWidget):
    def __init__(self):
        super().__init__()
        self.thread = None
        self.drag_offset = QPoint()
        self.initUI()

    def initUI(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.balao = BalaoQuadrinho()
        linha_balao = QHBoxLayout()
        linha_balao.setContentsMargins(0, 0, 0, 0)
        linha_balao.addStretch(1)
        linha_balao.addWidget(self.balao, stretch=8)

        self.label_avatar = AvatarLabel(self)
        self.label_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_avatar.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.label_avatar.arrastar_iniciado.connect(self.iniciar_arraste)
        self.label_avatar.arrastar_movido.connect(self.mover_janela)
        self.label_avatar.fechar_solicitado.connect(self.encerrar_app)
        self.carregar_avatar()

        self.input_campo = QLineEdit(self)
        self.input_campo.setPlaceholderText("Digite um comando e aperte Enter...")
        self.input_campo.returnPressed.connect(self.enviar_mensagem)
        self.input_campo.setStyleSheet("""
            QLineEdit {
                background-color: rgba(14, 10, 24, 238);
                color: #F3E8FF;
                border: 2px solid #9D4EDD;
                border-radius: 8px;
                padding: 6px 10px;
                font-family: Consolas, monospace;
                font-size: 12px;
            }
            QLineEdit::placeholder {
                color: #9D8BB8;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(2, 0, 2, 2)
        layout.setSpacing(0)
        layout.addLayout(linha_balao)
        layout.addWidget(self.label_avatar, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.input_campo)
        self.setLayout(layout)
        self.adjustSize()

    def carregar_avatar(self):
        pixmap = QPixmap(AVATAR_PATH)
        if pixmap.isNull():
            self.label_avatar.setText("[ capri.png não encontrado ]")
            self.label_avatar.setStyleSheet("color: #C77DFF; font-family: Consolas, monospace;")
            return

        escalado = pixmap.scaled(
            300,
            300,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.label_avatar.setPixmap(escalado)
        self.label_avatar.setFixedSize(escalado.size())

    def iniciar_arraste(self, global_pos: QPoint):
        self.drag_offset = global_pos - self.frameGeometry().topLeft()

    def mover_janela(self, global_pos: QPoint):
        self.move(global_pos - self.drag_offset)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.encerrar_app()
            return
        super().keyPressEvent(event)

    def encerrar_app(self):
        self.balao.timer_luz.stop()
        if self.thread and self.thread.isRunning():
            self.thread.requestInterruption()
            self.thread.quit()
            self.thread.wait(1500)
        self.hide()
        QApplication.quit()

    def closeEvent(self, event):
        self.encerrar_app()
        event.accept()

    def enviar_mensagem(self):
        texto = self.input_campo.text().strip()
        if not texto or (self.thread and self.thread.isRunning()):
            return

        self.input_campo.clear()
        self.input_campo.setDisabled(True)
        self.balao.set_texto("Processando sinapses...", pensando=True)
        self.adjustSize()

        self.thread = BrainThread(texto)
        self.thread.resposta_pronta.connect(self.exibir_resposta)
        self.thread.start()

    def exibir_resposta(self, resposta: str):
        self.balao.set_texto(resposta, pensando=False)
        self.input_campo.setDisabled(False)
        self.input_campo.setFocus()
        self.adjustSize()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    janela = CapriUI()
    janela.show()
    sys.exit(app.exec())