"""附件页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AttachmentPage.cpp。"""

import random
import tempfile
from pathlib import Path

from PySide6.QtCore import QFileInfo, QPointF, QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, vbox

Shad = load()

# 分组示例中横向附件宽度 w-64
GROUP_ITEM_WIDTH = 256 + 2 * FOCUS_RING_WIDTH
# 示例图片边长
PHOTO_SIZE = 360
# 上传示例的单个文件大小上限 10 MB
MAX_UPLOAD_SIZE = 10 * 1024 * 1024


def _create_column(parent, spacing):
    """纵向排列附件的容器，spacing 为附件可视间距；容器占满卡片宽度。"""
    column = QWidget(parent)
    layout = vbox(margins=(0, 0, 0, 0), spacing=spacing - 2 * FOCUS_RING_WIDTH)
    column.setLayout(layout)
    return column


def _create_photo(sky_top, sky_bottom, sun, far_hill, near_hill):
    """不依赖网络的示例图片：天空渐变、太阳与两层山丘。"""
    size = PHOTO_SIZE
    pixmap = QPixmap(size, size)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    sky = QLinearGradient(0, 0, 0, size)
    sky.setColorAt(0.0, sky_top)
    sky.setColorAt(1.0, sky_bottom)
    painter.fillRect(pixmap.rect(), sky)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(sun)
    painter.drawEllipse(QPointF(size * 0.68, size * 0.36), size * 0.12, size * 0.12)
    far = QPainterPath()
    far.moveTo(0, size * 0.72)
    far.cubicTo(size * 0.25, size * 0.52, size * 0.5, size * 0.78, size, size * 0.58)
    far.lineTo(size, size)
    far.lineTo(0, size)
    far.closeSubpath()
    painter.setBrush(far_hill)
    painter.drawPath(far)
    near = QPainterPath()
    near.moveTo(0, size * 0.86)
    near.cubicTo(size * 0.35, size * 0.7, size * 0.65, size * 0.95, size, size * 0.8)
    near.lineTo(size, size)
    near.lineTo(0, size)
    near.closeSubpath()
    painter.setBrush(near_hill)
    painter.drawPath(near)
    painter.end()
    return pixmap


def _photo_items():
    return [
        (
            "workspace.png",
            "PNG · 820 KB",
            _create_photo(
                QColor(0x93, 0xC5, 0xFD),
                QColor(0xE0, 0xF2, 0xFE),
                QColor(0xFD, 0xE0, 0x47),
                QColor(0x60, 0xA5, 0xFA),
                QColor(0x25, 0x63, 0xEB),
            ),
        ),
        (
            "desk-reference.jpg",
            "JPG · 1.1 MB",
            _create_photo(
                QColor(0xFD, 0xBA, 0x74),
                QColor(0xFE, 0xF3, 0xC7),
                QColor(0xFF, 0xFF, 0xFF),
                QColor(0xF9, 0x73, 0x16),
                QColor(0x9A, 0x34, 0x12),
            ),
        ),
        (
            "office-reference.jpg",
            "JPG · 940 KB",
            _create_photo(
                QColor(0x86, 0xEF, 0xAC),
                QColor(0xF0, 0xFD, 0xF4),
                QColor(0xFE, 0xF0, 0x8A),
                QColor(0x22, 0xC5, 0x5E),
                QColor(0x15, 0x80, 0x3D),
            ),
        ),
    ]


class AttachmentPage(ExamplePage):
    def __init__(self, parent=None, toaster=None):
        super().__init__(
            "附件",
            "ShadAttachment / ShadAttachmentGroup：显示文件或图片附件的图标、名称、上传状态与操作。",
            parent,
        )

        def notify(title, description):
            """操作按钮的反馈统一用 toast 显示。"""
            if toaster is not None:
                toaster.add(title, description)

        # 基础用法：图标、标题与描述，结束侧带操作按钮
        basic_card = self.add_section("基础用法", "图标、标题与描述，结束侧带操作按钮")
        basic_column = _create_column(self, 12)
        uploading_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.LoaderCircle, "sales-dashboard.pdf", "", basic_column
        )
        uploading_attachment.setDescription("上传中 · 64%")
        uploading_attachment.setState(Shad.ShadAttachmentType.State.Uploading)
        cancel_upload_action = uploading_attachment.addAction(Shad.ShadIconType.X, "")
        cancel_upload_action.setToolTip("取消上传")
        cancel_upload_action.setAccessibleName("取消上传")
        cancel_upload_action.clicked.connect(
            lambda: notify("已取消上传", "sales-dashboard.pdf")
        )
        code_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileCode, "message-renderer.tsx", "TypeScript · 12 KB", basic_column
        )
        remove_code_action = code_attachment.addAction(Shad.ShadIconType.X, "")
        remove_code_action.setToolTip("移除 message-renderer.tsx")
        remove_code_action.setAccessibleName("移除 message-renderer.tsx")
        remove_code_action.clicked.connect(
            lambda: notify("已移除附件", "message-renderer.tsx")
        )
        basic_column.layout().addWidget(uploading_attachment)
        basic_column.layout().addWidget(code_attachment)
        self.add_stretch_item(basic_card, basic_column)

        # 状态：等待、上传中、处理中、失败与完成五种状态
        state_card = self.add_section(
            "状态", "等待、上传中、处理中、失败与完成五种状态"
        )
        state_column = _create_column(self, 8)
        state_demos = [
            (Shad.ShadAttachmentType.State.Idle, Shad.ShadIconType.Clock, "selected-file.pdf", "等待上传"),
            (
                Shad.ShadAttachmentType.State.Uploading,
                Shad.ShadIconType.LoaderCircle,
                "design-system.zip",
                "上传中 · 64%",
            ),
            (
                Shad.ShadAttachmentType.State.Processing,
                Shad.ShadIconType.FileText,
                "market-research.pdf",
                "正在处理文档",
            ),
            (
                Shad.ShadAttachmentType.State.Error,
                Shad.ShadIconType.FileWarning,
                "financial-model.xlsx",
                "上传失败，请重试。",
            ),
            (
                Shad.ShadAttachmentType.State.Done,
                Shad.ShadIconType.Check,
                "uploaded-report.pdf",
                "已上传 · 1.8 MB",
            ),
        ]
        for state, icon, name, description in state_demos:
            attachment = Shad.ShadAttachment(icon, name, "", state_column)
            attachment.setDescription(description)
            attachment.setState(state)
            if state == Shad.ShadAttachmentType.State.Error:
                # 重试：进入上传中，2 秒后完成
                retry_action = attachment.addAction(Shad.ShadIconType.RefreshCw, "")
                retry_action.setToolTip("重新上传")
                retry_action.setAccessibleName("重新上传")

                def retry(_checked=False, target=attachment):
                    if target is None:
                        return
                    target.setState(Shad.ShadAttachmentType.State.Uploading)
                    target.setShadIcon(Shad.ShadIconType.LoaderCircle)
                    target.setDescription("上传中...")

                    def finish():
                        target.setState(Shad.ShadAttachmentType.State.Done)
                        target.setShadIcon(Shad.ShadIconType.Check)
                        target.setDescription("已上传 · 2.6 MB")

                    QTimer.singleShot(2000, finish)

                retry_action.clicked.connect(retry)
            remove_action = attachment.addAction(Shad.ShadIconType.X, "")
            remove_action.setToolTip("移除 " + name)
            remove_action.setAccessibleName("移除 " + name)
            remove_action.clicked.connect(
                lambda _checked=False, name=name: notify("已移除附件", name)
            )
            state_column.layout().addWidget(attachment)
        self.add_stretch_item(state_card, state_column)

        # 尺寸：默认、小号与超小三种尺寸
        size_card = self.add_section("尺寸", "setAttachmentSize：默认、小号与超小三种尺寸")
        size_column = _create_column(self, 12)
        medium_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileText, "", "PDF · 2.4 MB", size_column
        )
        medium_attachment.setTitle("默认附件")
        small_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileText, "", "PDF · 2.4 MB", size_column
        )
        small_attachment.setTitle("小号附件")
        small_attachment.setAttachmentSize(Shad.ShadAttachmentType.Size.Small)
        extra_small_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileText, "", "", size_column
        )
        extra_small_attachment.setTitle("超小附件")
        extra_small_attachment.setAttachmentSize(Shad.ShadAttachmentType.Size.ExtraSmall)
        size_column.layout().addWidget(medium_attachment)
        size_column.layout().addWidget(small_attachment)
        size_column.layout().addWidget(extra_small_attachment)
        self.add_stretch_item(size_card, size_column)

        # 图片：显示裁剪为正方形的图片附件，可点击打开
        image_card = self.add_section("图片", "显示裁剪为正方形的图片附件，可点击打开")
        photos = _photo_items()
        image_group = Shad.ShadAttachmentGroup(self)
        for name, meta, image in photos:
            attachment = Shad.ShadAttachment(image_group)
            attachment.setOrientation(Qt.Orientation.Vertical)
            attachment.setImage(image)
            attachment.setTitle(name)
            attachment.setDescription(meta)
            attachment.setClickable(True)
            attachment.setToolTip("打开 " + name)
            attachment.clicked.connect(
                lambda _checked=False, name=name: notify("打开图片", name)
            )
            remove_action = attachment.addAction(Shad.ShadIconType.X, "")
            remove_action.setToolTip("移除 " + name)
            remove_action.setAccessibleName("移除 " + name)
            remove_action.clicked.connect(attachment.deleteLater)
            image_group.addAttachment(attachment)
        self.add_stretch_item(image_card, image_group)

        # 分组：横向滚动的附件分组，可移除附件
        group_card = self.add_section("分组", "横向滚动的附件分组，可移除附件")
        file_group = Shad.ShadAttachmentGroup(self)
        file_items = [
            ("briefing-notes.pdf", "PDF · 1.4 MB", Shad.ShadIconType.FileText, None),
            # C++ 的 ShadIconType::None（枚举值 0），Python 里枚举关键字改名为 None_
            ("workspace.png", "PNG · 820 KB", Shad.ShadIconType.None_, photos[0][2]),
            ("customers.csv", "CSV · 18 KB", Shad.ShadIconType.Table, None),
            ("renderer.tsx", "TSX · 12 KB", Shad.ShadIconType.FileCode, None),
        ]
        for name, meta, icon, image in file_items:
            attachment = Shad.ShadAttachment(icon, name, meta, file_group)
            # 与 C++ 一致：无图片的项传空 QPixmap
            attachment.setImage(image if image is not None else QPixmap())
            attachment.setFixedWidth(GROUP_ITEM_WIDTH)
            remove_action = attachment.addAction(Shad.ShadIconType.X, "")
            remove_action.setToolTip("移除 " + name)
            remove_action.setAccessibleName("移除 " + name)
            remove_action.clicked.connect(attachment.deleteLater)
            file_group.addAttachment(attachment)
        self.add_stretch_item(group_card, file_group)

        # 可点击：setClickable(true)
        trigger_card = self.add_section(
            "可点击", "setClickable(true)：卡片可点击，悬停时背景变化"
        )
        trigger_column = _create_column(self, 12)
        preview_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileText, "research-summary.pdf", "", trigger_column
        )
        preview_attachment.setClickable(True)
        preview_attachment.setDescription("PDF · 3.2 MB · 点击预览")
        preview_attachment.setToolTip("预览 research-summary.pdf")
        preview_attachment.clicked.connect(lambda: notify("打开预览", "research-summary.pdf"))
        trigger_column.layout().addWidget(preview_attachment)
        self.add_stretch_item(trigger_card, trigger_column)

        # 链接：setUrl
        link_card = self.add_section("链接", "setUrl：点击卡片打开网址或本地文件")
        link_column = _create_column(self, 12)
        doc_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.ExternalLink,
            "ShadcnWidgetTools - GitHub",
            "github.com",
            link_column,
        )
        doc_attachment.setUrl(QUrl("https://github.com/RainbowCandyX/ShadcnWidgetTools"))
        link_column.layout().addWidget(doc_attachment)
        # 本地文件链接：在临时目录生成一个示例文本文件，setFile 读取文件信息
        file_attachment = Shad.ShadAttachment(link_column)
        readme_path = str(Path(tempfile.gettempdir()) / "ShadcnWidgetTools-readme.txt")
        try:
            with open(readme_path, "w", encoding="utf-8") as readme_file:
                readme_file.write(
                    "ShadcnWidgetTools 示例文件\n\n点击附件卡片时由系统默认程序打开。\n"
                )
            created = True
        except OSError:
            created = False
        if created and file_attachment.setFile(readme_path):
            file_attachment.setUrl(QUrl.fromLocalFile(readme_path))
        else:
            file_attachment.setShadIcon(Shad.ShadIconType.FileWarning)
            file_attachment.setTitle("readme.txt")
            file_attachment.setDescription("无法创建示例文件")
            file_attachment.setState(Shad.ShadAttachmentType.State.Error)
        link_column.layout().addWidget(file_attachment)
        # 不自动打开，由程序自己处理链接
        in_app_attachment = Shad.ShadAttachment(
            Shad.ShadIconType.FileText, "quarterly-review.pdf", "", link_column
        )
        in_app_attachment.setDescription("PDF · 4.1 MB · 程序内预览")
        in_app_attachment.setUrl(QUrl("https://example.com/files/quarterly-review.pdf"))
        in_app_attachment.setOpenExternalLinks(False)
        in_app_attachment.linkActivated.connect(
            lambda url: notify("在程序内预览", url.toString())
        )
        link_column.layout().addWidget(in_app_attachment)
        self.add_stretch_item(link_card, link_column)

        # 上传：拖入或选择文件，生成附件并模拟上传
        upload_card = self.add_section("上传", "拖入或选择文件，生成附件并模拟上传")
        upload_column = _create_column(self, 12)
        drop_zone = Shad.ShadFileDropZone(upload_column)
        drop_zone.setNameFilters(["图片与 PDF (*.png *.jpg *.jpeg *.gif *.webp *.pdf)"])
        drop_zone.setDescription(
            "或点击选择文件，支持 PNG、JPG、GIF、WebP、PDF，单个不超过 10 MB"
        )
        drop_zone.setMaximumFileSize(MAX_UPLOAD_SIZE)
        upload_group = Shad.ShadAttachmentGroup(upload_column)
        upload_group.hide()
        upload_column.layout().addWidget(drop_zone)
        upload_column.layout().addWidget(upload_group)

        def update_group_visibility():
            """全部移除后隐藏分组；附件删除完成后才能统计到正确数量。"""
            QTimer.singleShot(
                0, lambda: upload_group.setVisible(upload_group.count() > 0)
            )

        def on_files_selected(paths):
            for path in paths:
                attachment = Shad.ShadAttachment(upload_group)
                attachment.setFixedWidth(GROUP_ITEM_WIDTH)
                if not attachment.setFile(path):
                    attachment.deleteLater()
                    continue
                meta = attachment.getDescription()
                attachment.setState(Shad.ShadAttachmentType.State.Uploading)
                attachment.setDescription("上传中 · 0%")
                remove_action = attachment.addAction(Shad.ShadIconType.X, "")
                action_tool_tip = {"text": "取消上传"}
                remove_action.setToolTip(action_tool_tip["text"])
                remove_action.setAccessibleName(action_tool_tip["text"])
                remove_action.clicked.connect(attachment.deleteLater)
                attachment.destroyed.connect(update_group_visibility)
                # 模拟上传：每 100ms 前进一段，到 100% 后完成
                timer = QTimer(attachment)
                timer.setInterval(100)
                progress_state = {"progress": 0}

                def on_tick(target=attachment, current_timer=timer, meta=meta, action=remove_action):
                    progress_state["progress"] = min(
                        100, progress_state["progress"] + random.randint(4, 11)
                    )
                    if progress_state["progress"] < 100:
                        target.setDescription("上传中 · %d%%" % progress_state["progress"])
                        return
                    current_timer.stop()
                    target.setState(Shad.ShadAttachmentType.State.Done)
                    target.setDescription("已上传 · %s" % meta)
                    # 上传完成后按钮的含义变为移除
                    title = target.getTitle()
                    action.setToolTip("移除 " + title)
                    action.setAccessibleName("移除 " + title)

                timer.timeout.connect(on_tick)
                timer.start()
                # 新文件放在最前面
                upload_group.insertAttachment(0, attachment)
            upload_group.setVisible(upload_group.count() > 0)
            first = upload_group.attachmentAt(0)
            if first is not None:
                upload_group.scrollToAttachment(first)

        def on_files_rejected(paths, reason):
            if toaster is None:
                return
            names = [QFileInfo(path).fileName() for path in paths]
            toaster.add(
                "无法添加文件：" + reason, "、".join(names), Shad.ShadToastType.Type.Error
            )

        drop_zone.filesSelected.connect(on_files_selected)
        drop_zone.filesRejected.connect(on_files_rejected)
        self.add_stretch_item(upload_card, upload_column)
