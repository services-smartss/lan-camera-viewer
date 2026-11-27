"""เลือกช่องภาพที่จะแสดงบนจอ (และใช้กับโหมดสลับกล้อง)"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFrame, QHBoxLayout, QMessageBox, QScrollArea, QVBoxLayout, QWidget,
)

import theme
from camera_models import MODELS, channel_key, expand_cameras


def _brand(model: str) -> str:
    label = MODELS.get(model, MODELS["custom"])["label"]
    return label.split(" –")[0].split(" (")[0]


class ChannelPickerDialog(QDialog):
    def __init__(self, cfg: dict, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("เลือกช่อง")
        self.setWindowIcon(theme.icon("grid", theme.ACCENT))
        self.setMinimumWidth(420)
        self.resize(460, 520)

        self.all_cams = expand_cameras(cfg, apply_view=False)
        selected = cfg.get("view_channels")
        if isinstance(selected, list):
            selected_set = set(selected)
            # คีย์ที่ยังตรงกับช่องปัจจุบันเท่านั้น
            known = {channel_key(c) for c in self.all_cams}
            if selected_set & known:
                initially_on = selected_set
            else:
                initially_on = known  # คีย์เก่าหมด → ติ๊กทั้งหมด
        else:
            initially_on = {channel_key(c) for c in self.all_cams}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        head = theme.label("เลือกช่องที่จะแสดงบนจอ", "title")
        root.addWidget(head)
        hint = theme.label("โหมดสลับกล้องจะวนเฉพาะช่องที่ติ๊กไว้ · กล้องที่ปิดในตั้งค่าจะไม่ขึ้นที่นี่", "muted")
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.count = theme.label("", "muted")
        root.addWidget(self.count)

        card = QWidget()
        card.setProperty("card", True)
        cv = QVBoxLayout(card)
        cv.setContentsMargins(8, 8, 8, 8)
        cv.setSpacing(2)

        self.checks: list[tuple[dict, QCheckBox]] = []
        if not self.all_cams:
            cv.addWidget(theme.label("ยังไม่มีกล้องที่เปิดใช้ – ไปเพิ่มในตั้งค่าก่อน", "muted"))
        else:
            for c in self.all_cams:
                row = QCheckBox(f"{c['name']}  ·  {c['ip']}  ·  {_brand(c.get('model', 'custom'))}")
                row.setChecked(channel_key(c) in initially_on)
                row.toggled.connect(self._update_count)
                cv.addWidget(row)
                self.checks.append((c, row))
        cv.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(card)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(scroll, 1)

        tools = QHBoxLayout()
        b_all = theme.btn("เลือกทั้งหมด", kind="ghost")
        b_all.clicked.connect(lambda: self._set_all(True))
        b_none = theme.btn("ล้าง", kind="ghost")
        b_none.clicked.connect(lambda: self._set_all(False))
        tools.addWidget(b_all)
        tools.addWidget(b_none)
        tools.addStretch()
        root.addLayout(tools)

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = theme.btn("ยกเลิก", kind="ghost")
        cancel.clicked.connect(self.reject)
        ok = theme.btn("นำไปใช้", "check", kind="primary", color="#ffffff")
        ok.clicked.connect(self._apply)
        actions.addWidget(cancel)
        actions.addWidget(ok)
        root.addLayout(actions)

        self._update_count()

    def _set_all(self, on: bool):
        for _, chk in self.checks:
            chk.setChecked(on)

    def _update_count(self):
        n = sum(chk.isChecked() for _, chk in self.checks)
        self.count.setText(f"เลือกแล้ว {n} / {len(self.checks)} ช่อง")

    def _apply(self):
        chosen = [channel_key(c) for c, chk in self.checks if chk.isChecked()]
        if self.checks and not chosen:
            QMessageBox.warning(self, "เลือกช่อง", "ต้องเลือกอย่างน้อย 1 ช่อง")
            return
        if len(chosen) == len(self.checks):
            self.cfg.pop("view_channels", None)  # ทั้งหมด = ไม่ล็อกชุดย่อย (กล้องใหม่จะขึ้นเอง)
        else:
            self.cfg["view_channels"] = chosen
        self.accept()
