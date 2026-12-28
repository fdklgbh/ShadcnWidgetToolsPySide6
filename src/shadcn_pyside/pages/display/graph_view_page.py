"""关系图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/GraphViewPage.cpp。"""

import math

from PySide6.QtCore import QPointF

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Icon = Shad.ShadIconType.IconName
Color = Shad.ShadThemeType.ThemeColor
Layout = Shad.ShadGraphType.Layout
EdgeStyle = Shad.ShadGraphType.EdgeStyle

kGraphHeight = 420
kStyleGraphHeight = 260
kFastLatency = 50
kSlowLatency = 150
kBaseWeight = 0.7
kWeightScale = 3.0
kStyleColumn = 170.0
kStyleRow = 90.0

kGateway = "gateway"


def add_host(view, node_id, address, icon):
    node = view.addNode(node_id, node_id)
    node.setDescription(address)
    node.setIcon(icon)
    node.setColor(Color.Secondary)
    return node


def add_link(view, source, target, latency):
    edge = view.addEdge(source, target)
    edge.setLabel("{} ms".format(latency))
    if latency < kFastLatency:
        edge_color = Color.Chart2
    elif latency < kSlowLatency:
        edge_color = Color.Chart3
    else:
        edge_color = Color.Chart5
    edge.setColor(edge_color)
    edge.setWeight(kBaseWeight + math.log10(max(1, latency)) / kWeightScale)
    return edge


def add_network(view):
    view.beginUpdate()
    add_host(view, kGateway, "10.0.0.1", Icon.Router).setColor(Color.Primary)
    add_host(view, "shanghai", "10.0.0.2", Icon.Server)
    add_host(view, "hongkong", "10.0.0.3", Icon.Server)
    add_host(view, "guangzhou", "10.0.0.4", Icon.Server).setBorderStyle(EdgeStyle.Dashed)
    add_host(view, "laptop", "10.0.0.5", Icon.Laptop)
    add_host(view, "frankfurt", "10.0.0.6", Icon.Cloud)
    add_host(view, "tokyo", "10.0.0.7", Icon.Server)
    add_link(view, kGateway, "shanghai", 7)
    add_link(view, kGateway, "hongkong", 3)
    add_link(view, kGateway, "guangzhou", 7)
    add_link(view, kGateway, "laptop", 134)
    add_link(view, kGateway, "frankfurt", 306)
    add_link(view, kGateway, "tokyo", 48)
    add_link(view, "shanghai", "hongkong", 26)
    add_link(view, "shanghai", "tokyo", 38)
    add_link(view, "hongkong", "tokyo", 52)
    add_link(view, "hongkong", "laptop", 161)
    add_link(view, "frankfurt", "laptop", 95)
    add_link(view, "tokyo", "frankfurt", 240)
    view.setCenterNode(kGateway)
    view.endUpdate()


def shortest_path(view, source, target):
    """对应 C++ 的 shortestPath：在无向图上做 BFS。"""
    previous = {source: ""}
    queue = [source]
    head = 0
    while head < len(queue) and target not in previous:
        current = queue[head]
        head += 1
        for edge in view.edges():
            if edge.getSourceId() != current and edge.getTargetId() != current:
                continue
            next_id = edge.getTargetId() if edge.getSourceId() == current else edge.getSourceId()
            if next_id not in previous:
                previous[next_id] = current
                queue.append(next_id)
    path = []
    if target not in previous:
        return path
    current = target
    while current:
        path.insert(0, current)
        current = previous.get(current, "")
    return path


def add_style_node(view, node_id, column, row, icon, color):
    node = view.addNode(node_id, node_id)
    node.setIcon(icon)
    node.setColor(color)
    node.setPosition(QPointF(column * kStyleColumn, row * kStyleRow))
    return node


class GraphViewPage(ExamplePage):
    """ShadGraphView / ShadGraphNode / ShadGraphEdge 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "关系图",
            "ShadGraphView：节点连线图，支持自动布局、平移缩放、选中与路径高亮，"
            "适合展示网络拓扑、依赖关系与流程。",
            parent,
        )

        self._build_basic()
        self._build_style()
        self._build_path()
        self._build_update()

    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "addNode 与 addEdge 添加节点和连线，setLayoutMode 切换力导向、径向与圆形布局；"
            "拖动空白处平移，滚轮缩放，拖动节点会固定它的位置，悬停时高亮相连的节点与连线",
        )
        view = Shad.ShadGraphView(self)
        view.setFixedHeight(kGraphHeight)
        add_network(view)
        local_node = view.node(kGateway)
        isolated_node = view.node("guangzhou")
        local_node.setBadgeText("本机")
        isolated_node.setToolTip("只与 gateway 相连")

        layout_switch = Shad.ShadSegmented(self)
        layout_switch.addItem("")
        layout_switch.addItem("")
        layout_switch.addItem("")
        layout_switch.setCurrentIndex(0)
        layout_switch.setItemText(0, "力导向")
        layout_switch.setItemText(1, "径向")
        layout_switch.setItemText(2, "圆形")

        def set_layout_mode(index):
            if index == 0:
                view.setLayoutMode(Layout.ForceDirected)
            elif index == 1:
                view.setLayoutMode(Layout.Radial)
            else:
                view.setLayoutMode(Layout.Circular)

        layout_switch.currentIndexChanged.connect(set_layout_mode)

        label_switch = Shad.ShadSwitch(self)
        label_switch.setChecked(True)
        label_switch.setText("显示连线文字")
        label_switch.toggled.connect(view.setEdgeLabelsVisible)

        basic_status = Shad.ShadLabel(self)
        basic_status.setColorRole(Color.MutedForeground)
        basic_status.setText("点击节点、连线或空白处")

        def show_status(text):
            basic_status.setText(text)

        view.nodeClicked.connect(lambda node_id: show_status("点击了节点 {}".format(node_id)))
        view.nodeDoubleClicked.connect(
            lambda node_id: show_status("双击了节点 {}".format(node_id))
        )
        view.edgeClicked.connect(
            lambda source_id, target_id: show_status(
                "点击了 {} 与 {} 之间的连线".format(source_id, target_id)
            )
        )
        view.backgroundClicked.connect(lambda: show_status("点击了空白处"))

        self.add_row(card, [layout_switch, label_switch])
        self.add_stretch_item(card, view)
        self.add_item(card, basic_status)

    def _build_style(self):
        card = self.add_section(
            "样式",
            "节点可以设置图标、颜色、徽章与虚线描边，连线可以设置颜色、线型、线宽与箭头；"
            "Manual 布局下节点的位置完全由 setPosition 决定",
        )
        view = Shad.ShadGraphView(self)
        view.setFixedHeight(kStyleGraphHeight)
        view.setLayoutMode(Layout.Manual)
        view.beginUpdate()
        add_style_node(view, "API", 0, 0, Icon.Globe, Color.Primary)
        add_style_node(view, "Queue", 1, 0, Icon.None_, Color.Chart3).setBadgeText("12")
        add_style_node(view, "Worker", 2, 0, Icon.Server, Color.Secondary)
        add_style_node(view, "Database", 3, -1, Icon.Database, Color.Chart2)
        add_style_node(view, "Cache", 3, 1, Icon.HardDrive, Color.Muted).setBorderStyle(
            EdgeStyle.Dotted
        )

        request_edge = view.addEdge("API", "Queue")
        request_edge.setDirected(True)
        request_edge.setColor(Color.Foreground)
        request_edge.setWidth(2.0)
        consume_edge = view.addEdge("Queue", "Worker")
        consume_edge.setDirected(True)
        consume_edge.setColor(Color.Chart3)
        write_edge = view.addEdge("Worker", "Database")
        write_edge.setDirected(True)
        write_edge.setColor(Color.Chart2)
        write_edge.setLabel("SQL")
        cache_edge = view.addEdge("Worker", "Cache")
        cache_edge.setStyle(EdgeStyle.Dashed)
        cache_edge.setColor(Color.MutedForeground)
        cache_edge.setLabel("TTL 60s")
        view.endUpdate()
        self.add_stretch_item(card, view)

    def _build_path(self):
        card = self.add_section(
            "路径高亮",
            "setHighlightedPath 高亮一条路径，其余元素变淡；setPathAnimated(true) 让路径上的连线"
            "显示为沿路径方向流动的虚线。点击任意节点，高亮从 gateway 到它的最短路径",
        )
        view = Shad.ShadGraphView(self)
        view.setFixedHeight(kGraphHeight)
        view.setLayoutMode(Layout.Radial)
        view.setPathAnimated(True)
        add_network(view)
        view.setHighlightedPath(shortest_path(view, kGateway, "frankfurt"))
        view.nodeClicked.connect(
            lambda node_id: view.setHighlightedPath(shortest_path(view, kGateway, node_id))
        )

        flow_switch = Shad.ShadSwitch(self)
        flow_switch.setChecked(True)
        flow_switch.setText("流动动画")
        flow_switch.toggled.connect(view.setPathAnimated)

        clear_path_button = Shad.ShadButton(self)
        clear_path_button.setVariant(Shad.ShadButtonType.Variant.Outline)
        clear_path_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        clear_path_button.setText("清除高亮")

        def clear_path():
            view.setHighlightedPath([])
            view.setSelectedNode("")

        clear_path_button.clicked.connect(clear_path)
        self.add_row(card, [flow_switch, clear_path_button])
        self.add_stretch_item(card, view)

    def _build_update(self):
        card = self.add_section(
            "增量更新",
            "beginUpdate 与 endUpdate 之间的修改合并成一次布局：已有节点保持位置，"
            "新节点出现在邻居附近，适合定时刷新的数据；relayout 重新计算全部未固定节点的位置",
        )
        view = Shad.ShadGraphView(self)
        view.setFixedHeight(kGraphHeight)
        add_network(view)

        state = {"added": [], "counter": 0}

        add_node_button = Shad.ShadButton(self)
        add_node_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        add_node_button.setText("添加节点")

        remove_node_button = Shad.ShadButton(self)
        remove_node_button.setVariant(Shad.ShadButtonType.Variant.Outline)
        remove_node_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        remove_node_button.setText("移除节点")

        relayout_button = Shad.ShadButton(self)
        relayout_button.setVariant(Shad.ShadButtonType.Variant.Outline)
        relayout_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        relayout_button.setText("重新布局")

        def add_node():
            nodes = view.nodes()
            state["counter"] += 1
            node_id = "node-{}".format(state["counter"])
            neighbor = nodes[state["counter"] % len(nodes)].getId()
            view.beginUpdate()
            add_host(view, node_id, "10.0.1.{}".format(state["counter"]), Icon.Monitor)
            add_link(view, node_id, neighbor, 20 + state["counter"] * 15)
            view.endUpdate()
            state["added"].append(node_id)

        def remove_node():
            if state["added"]:
                view.removeNode(state["added"].pop())

        add_node_button.clicked.connect(add_node)
        remove_node_button.clicked.connect(remove_node)
        relayout_button.clicked.connect(lambda: view.relayout())

        self.add_row(card, [add_node_button, remove_node_button, relayout_button])
        self.add_stretch_item(card, view)

