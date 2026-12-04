import json
from exporter import export_mod, new_id
from PySide6.QtWidgets import QCheckBox
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QPainter,QPainterPath
from PySide6.QtWidgets import QApplication,QWidget,QHBoxLayout,QVBoxLayout,QFormLayout,QLineEdit,QSlider,QPushButton,QColorDialog,QFileDialog,QComboBox,QSpinBox,QMessageBox,QLabel

class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.body=QColor("#b79be8")
        self.eyes=QColor("#222233")
        self.setMinimumSize(300,280)
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor("#252932"))
        p.translate(self.width()/2,self.height()/2)
        s=min(self.width()/300,self.height()/280)
        p.scale(s,s)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.body)
        tail=QPainterPath()
        tail.moveTo(20,55)
        tail.cubicTo(80,90,110,75,130,30)
        tail.cubicTo(125,115,65,115,15,80)
        tail.closeSubpath()
        p.drawPath(tail)
        for rect in [(-42,-15,84,110),(-48,-75,96,80),(-42,-105,25,55),(17,-105,25,55),(-48,65,38,28),(10,65,38,28)]:
            p.drawEllipse(*rect)
        p.setBrush(self.eyes)
        p.drawEllipse(-25,-45,13,20)
        p.drawEllipse(12,-45,13,20)

class Editor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Slugcat Creator 0.2")
        self.preview=Preview()
        self.ident=new_id()
        root=QHBoxLayout(self)
        root.addWidget(self.preview,1)
        panel=QVBoxLayout()
        root.addLayout(panel,1)
        form=QFormLayout()
        panel.addLayout(form)
        self.name=QLineEdit("Mooncat")
        form.addRow("Имя",self.name)
        for label,attr in [("Цвет тела","body"),("Цвет глаз","eyes")]:
            b=QPushButton("Выбрать цвет")
            b.clicked.connect(lambda checked=False,a=attr:self.pick(a))
            form.addRow(label,b)
        self.stats={}
        for key,label in [("speed","Бег"),("climb","Лазание"),("throw","Сила броска"),("mass","Масса"),("stealth","Скрытность"),("breath","Запас воздуха")]:
            s=QSlider(Qt.Orientation.Horizontal)
            s.setRange(1,20)
            s.setValue(10)
            self.stats[key]=s
            form.addRow(label,s)
        self.food=QSpinBox()
        self.capacity=QSpinBox()
        for w,v in [(self.food,4),(self.capacity,7)]:
            w.setRange(1,20)
            w.setValue(v)
        form.addRow("Еда для сна",self.food)
        form.addRow("Запас еды",self.capacity)
        self.diet=QComboBox()
        for label,key in [("Всеядный","omnivore"),("Растительноядный","herbivore"),("Хищник","carnivore")]:
            self.diet.addItem(label,key)
        form.addRow("Питание",self.diet)
        self.room=QLineEdit("SU_S01")
        form.addRow("Стартовая комната",self.room)
        self.back=QCheckBox()
        self.glow=QCheckBox()
        form.addRow("Копьё на спине",self.back)
        form.addRow("Свечение",self.glow)
        for label,fn in [("Сохранить",self.save),("Открыть",self.load),("Новый персонаж",self.new_character),("Установить в Rain World",self.install)]:
            b=QPushButton(label)
            b.clicked.connect(fn)
            panel.addWidget(b)
        panel.addWidget(QLabel("Требуется установленный SlugBase 2."))
    def pick(self,a):
        c=QColorDialog.getColor(getattr(self.preview,a),self)
        if c.isValid():
            setattr(self.preview,a,c)
            self.preview.update()
    def new_character(self):
        self.ident=new_id()
        self.name.setText("New Slugcat")
    def data(self):
        return dict(version=1,id=self.ident,name=self.name.text(),body=self.preview.body.name(),eyes=self.preview.eyes.name(),stats={k:v.value() for k,v in self.stats.items()},food=self.food.value(),capacity=self.capacity.value(),diet=self.diet.currentData(),room=self.room.text(),back_spear=self.back.isChecked(),glow=self.glow.isChecked())
    def install(self):
        path=QFileDialog.getExistingDirectory(self,"Выбери папку Rain World или StreamingAssets/mods")
        if not path:return
        root=Path(path)
        mods=root/"RainWorld_Data"/"StreamingAssets"/"mods" if root.name.lower()!="mods" else root
        try:
            if not mods.is_dir():raise ValueError("Папка mods не найдена")
            folder=export_mod(mods,self.data())
            QMessageBox.information(self,"Готово",str(folder)+"\nВключи SlugBase и персонажа в Remix, перезапусти игру.")
        except (OSError,ValueError,KeyError) as e: QMessageBox.warning(self,"Ошибка",str(e))
    def save(self):
        if self.food.value()>self.capacity.value():
            QMessageBox.warning(self,"Ошибка","Недостаточная вместимость еды.")
            return
        path,_=QFileDialog.getSaveFileName(self,"Сохранить","","Slugcat (*.json)")
        if not path:return
        d=self.data()
        try:
            Path(path).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
        except OSError as e: QMessageBox.warning(self,"Ошибка",str(e))
    def load(self):
        path,_=QFileDialog.getOpenFileName(self,"Открыть","","Slugcat (*.json)")
        if not path:return
        try:
            d=json.loads(Path(path).read_text(encoding="utf-8"))
            if d["version"]!=1:raise ValueError("Unsupported version")
            self.ident=d.get("id") or new_id()
            self.room.setText(d.get("room","SU_S01"))
            self.back.setChecked(d.get("back_spear",False))
            self.glow.setChecked(d.get("glow",False))
            self.name.setText(d["name"])
            for a in ("body","eyes"):setattr(self.preview,a,QColor(d[a]))
            for k,v in self.stats.items():v.setValue(int(d["stats"][k]))
            self.food.setValue(int(d["food"]))
            self.capacity.setValue(int(d["capacity"]))
            self.diet.setCurrentIndex(max(0,self.diet.findData(d["diet"])))
            self.preview.update()
        except (OSError,ValueError,KeyError,TypeError) as e: QMessageBox.warning(self,"Ошибка",str(e))

if __name__=="__main__":
    app=QApplication([])
    w=Editor()
    w.resize(850,500)
    w.show()
    app.exec()
