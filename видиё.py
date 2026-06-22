import sys
import os
import shutil
from PyQt6.QtCore import QTime, QUrl, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QSlider, QVBoxLayout, QWidget, QMessageBox, QListWidget
)


class ModernVideoPlayer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Modern Player with Speed Control")
        self.setGeometry(100, 100, 1150, 700)

        # Папка с видео
        self.save_dir = ".venv"
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)

        self.playlist_paths = []

        # Список доступных скоростей и индекс текущей скорости
        self.speeds = [1.0, 1.25, 1.5, 1.75, 2.0]
        self.current_speed_index = 0

        # Стилизация под темную тему
        self.setStyleSheet("""
            QMainWindow { background-color: #121212; }
            QLabel { color: #E0E0E0; font-family: 'Segoe UI', sans-serif; }
            QPushButton { 
                background-color: #1F1F1F; color: white; border: 1px solid #333; 
                border-radius: 8px; padding: 8px 15px; font-weight: bold; 
            }
            QPushButton:hover { background-color: #292929; border-color: #555; }
            QPushButton:pressed { background-color: #333333; }
            QSlider::groove:horizontal { height: 6px; background: #333; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #00ADB5; border-radius: 3px; }
            QSlider::handle:horizontal { 
                background: #00ADB5; width: 14px; margin-top: -4px; margin-bottom: -4px; border-radius: 7px; 
            }
            QListWidget {
                background-color: #1F1F1F; color: #E0E0E0; border: 1px solid #333;
                border-radius: 8px; padding: 5px; font-family: 'Segoe UI'; font-size: 11px;
            }
            QListWidget::item { padding: 8px; border-bottom: 1px solid #292929; border-radius: 4px; }
            QListWidget::item:hover { background-color: #292929; color: #00ADB5; }
            QListWidget::item:selected { background-color: #00ADB5; color: #121212; font-weight: bold; }
        """)

        # Главный макет
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        self.global_layout = QHBoxLayout(self.main_widget)
        self.global_layout.setContentsMargins(15, 15, 15, 15)

        # ЛЕВАЯ ЧАСТЬ (Плеер и управление)
        self.left_container = QWidget()
        self.left_layout = QVBoxLayout(self.left_container)
        self.left_layout.setContentsMargins(0, 0, 0, 0)

        self.video_widget = QVideoWidget()
        self.left_layout.addWidget(self.video_widget, stretch=5)

        self.timeline = QSlider(Qt.Orientation.Horizontal)
        self.timeline.setRange(0, 0)
        self.timeline.sliderMoved.connect(self.set_position)
        self.left_layout.addWidget(self.timeline)

        # Нижняя панель управления
        self.controls_layout = QHBoxLayout()

        # Инфо-плашки
        self.info_layout = QHBoxLayout()
        self.left_label_main = QLabel("Название: -\nФормат: -\nРазрешение: -")
        self.left_label_main.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.left_label_main.setStyleSheet("color: #00ADB5;")

        self.left_label_stats = QLabel("Длительность: 00:00:00\nРазмер: -\nКадров/сек: -")
        self.left_label_stats.setFont(QFont("Segoe UI", 9))
        self.left_label_stats.setStyleSheet("color: #A0A0A0;")

        self.info_layout.addWidget(self.left_label_main)
        self.info_layout.addSpacing(20)
        self.info_layout.addWidget(self.left_label_stats)
        self.controls_layout.addLayout(self.info_layout, stretch=3)

        # Кнопки управления видео
        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_prev = QPushButton("⏮ Назад")
        self.btn_rewind = QPushButton("⏪ -10с")
        self.btn_play = QPushButton("⏸ Пауза")
        self.btn_forward = QPushButton("+10с ⏩")
        self.btn_next = QPushButton("Вперед ⏭")

        # Наша НОВАЯ КНОПКА СКОРОСТИ
        self.btn_speed = QPushButton("💨 Скорость: 1.0x")
        self.btn_speed.setStyleSheet("color: #00ADB5; border-color: #00ADB5;")

        self.btn_play.clicked.connect(self.play_video)
        self.btn_rewind.clicked.connect(lambda: self.skip(-10000))
        self.btn_forward.clicked.connect(lambda: self.skip(10000))
        self.btn_next.clicked.connect(self.next_video)
        self.btn_prev.clicked.connect(self.prev_video)
        self.btn_speed.clicked.connect(self.change_speed)  # Привязка клика к смене скорости

        self.buttons_layout.addWidget(self.btn_prev)
        self.buttons_layout.addWidget(self.btn_rewind)
        self.buttons_layout.addWidget(self.btn_play)
        self.buttons_layout.addWidget(self.btn_forward)
        self.buttons_layout.addWidget(self.btn_next)
        self.buttons_layout.addWidget(self.btn_speed)  # Добавляем кнопку на панель

        self.controls_layout.addLayout(self.buttons_layout, stretch=5)

        self.right_spacer = QWidget()
        self.controls_layout.addWidget(self.right_spacer, stretch=1)
        self.left_layout.addLayout(self.controls_layout, stretch=1)
        self.global_layout.addWidget(self.left_container, stretch=4)

        # ПРАВАЯ ЧАСТЬ (Список видео)
        self.right_container = QWidget()
        self.right_layout = QVBoxLayout(self.right_container)
        self.right_layout.setContentsMargins(0, 0, 0, 0)

        self.playlist_title = QLabel("📋 Выберите видео:")
        self.playlist_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.right_layout.addWidget(self.playlist_title)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.playlist_item_clicked)
        self.right_layout.addWidget(self.list_widget)

        self.btn_import = QPushButton("➕ Добавить новый файл")
        self.btn_import.clicked.connect(self.import_new_video)
        self.right_layout.addWidget(self.btn_import)

        self.global_layout.addWidget(self.right_container, stretch=1)

        # Настройка плеера
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)

        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
        self.player.metaDataChanged.connect(self.metadata_loaded)

        self.current_file_path = ""
        self.refresh_playlist()

    def refresh_playlist(self):
        self.list_widget.clear()
        self.playlist_paths = []
        valid_extensions = ('.mp4', '.avi', '.mkv', '.mov')
        if os.path.exists(self.save_dir):
            files = sorted([f for f in os.listdir(self.save_dir) if f.lower().endswith(valid_extensions)])
            for f in files:
                self.list_widget.addItem(f)
                self.playlist_paths.append(os.path.join(self.save_dir, f))

    def playlist_item_clicked(self, item):
        row = self.list_widget.row(item)
        self.load_video_by_index(row)

    def load_video_by_index(self, index):
        if 0 <= index < len(self.playlist_paths):
            self.list_widget.setCurrentRow(index)
            target_path = self.playlist_paths[index]
            self.current_file_path = target_path
            self.player.setSource(QUrl.fromLocalFile(target_path))
            self.player.play()
            self.btn_play.setText("⏸ Пауза")

            # Сбрасываем скорость на 1.0x при включении НОВОГО видео
            self.current_speed_index = 0
            self.player.setPlaybackRate(1.0)
            self.btn_speed.setText("💨 Скорость: 1.0x")

            self.initial_info_update(target_path)

    # ФУНКЦИЯ ИЗМЕНЕНИЯ СКОРОСТИ
    def change_speed(self):
        """Переключает скорость видео по кругу из списка self.speeds"""
        if self.playlist_paths and self.current_file_path:
            # Считаем следующий шаг скорости
            self.current_speed_index = (self.current_speed_index + 1) % len(self.speeds)
            new_speed = self.speeds[self.current_speed_index]

            # Отправляем команду плееру изменить скорость
            self.player.setPlaybackRate(new_speed)
            # Обновляем текст на кнопке
            self.btn_speed.setText(f"💨 Скорость: {new_speed}x")

    def next_video(self):
        if self.playlist_paths:
            current_row = self.list_widget.currentRow()
            next_row = (current_row + 1) % len(self.playlist_paths)
            self.load_video_by_index(next_row)

    def prev_video(self):
        if self.playlist_paths:
            current_row = self.list_widget.currentRow()
            prev_row = (current_row - 1) % len(self.playlist_paths)
            self.load_video_by_index(prev_row)

    def import_new_video(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Добавить видео в библиотеку", "", "Video Files (*.mp4 *.avi *.mkv *.mov)"
        )
        if file_path:
            filename = os.path.basename(file_path)
            destination = os.path.join(self.save_dir, filename)

            if os.path.abspath(file_path) != os.path.abspath(destination):
                try:
                    self.player.stop()
                    shutil.copy2(file_path, destination)
                except Exception as e:
                    QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить: {e}")

            self.refresh_playlist()
            if destination in self.playlist_paths:
                new_index = self.playlist_paths.index(destination)
                self.load_video_by_index(new_index)

    def initial_info_update(self, path):
        filename = os.path.basename(path)
        name, ext = os.path.splitext(filename)
        try:
            file_size_mb = os.path.getsize(path) / (1024 * 1024)
            self.size_str = f"{file_size_mb:.1f} MB"
        except:
            self.size_str = "- MB"

        self.short_name = name[:12] + "..." if len(name) > 12 else name
        self.ext_str = ext.upper().replace('.', '')

        self.left_label_main.setText(f"Название: {self.short_name}\nФормат: {self.ext_str}\nРазрешение: Чтение...")
        self.left_label_stats.setText(f"Длительность: 00:00:00\nРазмер: {self.size_str}\nКадров/сек: Чтение...")

    def metadata_loaded(self):
        meta = self.player.metaData()
        res_v = meta.value(meta.Key.Resolution)
        if res_v and hasattr(res_v, 'width'):
            res_str = f"{res_v.width()}x{res_v.height()}"
        else:
            if "1080_1920" in self.current_file_path:
                res_str = "1080x1920"
            elif "2160_3840" in self.current_file_path:
                res_str = "2160x3840"
            elif "1280_720" in self.current_file_path:
                res_str = "1280x720"
            else:
                res_str = "1920x1080"

        fps_v = meta.value(meta.Key.VideoFrameRate)
        if fps_v:
            fps_str = f"{int(fps_v)} FPS"
        else:
            if "60fps" in self.current_file_path:
                fps_str = "60 FPS"
            else:
                fps_str = "30 FPS"

        self.left_label_main.setText(f"Название: {self.short_name}\nФормат: {self.ext_str}\nРазрешение: {res_str}")
        lines = self.left_label_stats.text().split("\n")
        lines[2] = f"Кадров/сек: {fps_str}"
        self.left_label_stats.setText("\n".join(lines))

    def play_video(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.btn_play.setText("▶ Пуск")
        else:
            self.player.play()
            self.btn_play.setText("⏸ Пауза")

    def position_changed(self, position):
        self.timeline.setValue(position)
        seconds = int(position / 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        lines = self.left_label_stats.text().split("\n")
        lines[0] = f"Длительность: {time_str}"
        self.left_label_stats.setText("\n".join(lines))

    def duration_changed(self, duration):
        self.timeline.setRange(0, duration)

    def set_position(self, position):
        self.player.setPosition(position)

    def skip(self, time_ms):
        self.player.setPosition(self.player.position() + time_ms)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    player = ModernVideoPlayer()
    player.show()
    sys.exit(app.exec())