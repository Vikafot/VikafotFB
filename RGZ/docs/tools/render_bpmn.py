"""Генерация docs/process.bpmn (BPMN 2.0 + DI) и docs/process.png из bpmn_spec.

Запуск из корня репозитория:  python docs/tools/render_bpmn.py
"""

import textwrap
import xml.dom.minidom
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from bpmn_spec import (  # noqa: E402
    CANVAS,
    EDGES,
    EVENT_MESSAGE_REFS,
    EVENT_R,
    GW,
    MESSAGE_FLOW_REFS,
    MESSAGES,
    NODES,
    POOLS,
    TASK_H,
    TASK_W,
)
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent
NODE_BY_ID = {n["id"]: n for n in NODES}


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ----------------------------- BPMN XML -------------------------------------


def node_xml(node: dict) -> str:
    nid, ntype, name = node["id"], node["type"], node["name"]
    inner = ""
    if nid in EVENT_MESSAGE_REFS:
        inner = f'<bpmn2:messageEventDefinition messageRef="{EVENT_MESSAGE_REFS[nid]}" />'
    if nid == "IntermediateEvent_Timer":
        inner = "<bpmn2:timerEventDefinition><bpmn2:timeDuration>P30D</bpmn2:timeDuration></bpmn2:timerEventDefinition>"
    tag = {
        "task": "bpmn2:task",
        "start": "bpmn2:startEvent",
        "intermediate": "bpmn2:intermediateCatchEvent",
        "end": "bpmn2:endEvent",
        "xor": "bpmn2:exclusiveGateway",
        "and": "bpmn2:parallelGateway",
        "eventbased": "bpmn2:eventBasedGateway",
    }[ntype]
    if inner:
        return f"<{tag} id=\"{nid}\" name=\"{esc(name)}\">{inner}</{tag}>"
    return f'<{tag} id="{nid}" name="{esc(name)}" />'


def build_xml() -> str:
    lanes = POOLS[1]["lanes"]
    lane_nodes = {lane["id"]: [] for lane in lanes}
    for node in NODES:
        lane_nodes[node["lane"]].append(node["id"])

    parts = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    parts.append(
        '<bpmn2:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
        ' xmlns:bpmn2="http://www.omg.org/spec/BPMN/20100524/MODEL"'
        ' xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"'
        ' xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"'
        ' xmlns:di="http://www.omg.org/spec/DD/20100524/DI"'
        ' id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn">'
    )
    for mid, mname in MESSAGES.items():
        parts.append(f'<bpmn2:message id="{mid}" name="{esc(mname)}" />')
    parts.append('<bpmn2:collaboration id="Collaboration_1">')
    parts.append(
        '<bpmn2:participant id="Participant_Applicant" name="Абитуриент" />'
    )
    parts.append(
        '<bpmn2:participant id="Participant_Commission"'
        ' name="Приёмная комиссия" processRef="Process_Commission" />'
    )
    for edge in EDGES:
        if edge["kind"] != "msg":
            continue
        mref = MESSAGE_FLOW_REFS[edge["id"]]
        parts.append(
            f'<bpmn2:messageFlow id="{edge["id"]}" sourceRef="{edge["src"]}"'
            f' targetRef="{edge["dst"]}" messageRef="{mref}" />'
        )
    parts.append("</bpmn2:collaboration>")
    parts.append(
        '<bpmn2:process id="Process_Commission" name="Обработка заявления'
        ' абитуриента" isExecutable="false">'
    )
    parts.append('<bpmn2:laneSet id="LaneSet_1">')
    for lane in lanes:
        parts.append(f'<bpmn2:lane id="{lane["id"]}" name="{esc(lane["name"])}">')
        for ref in lane_nodes[lane["id"]]:
            parts.append(f'<bpmn2:flowNodeRef>{ref}</bpmn2:flowNodeRef>')
        parts.append("</bpmn2:lane>")
    parts.append("</bpmn2:laneSet>")
    for node in NODES:
        parts.append(node_xml(node))
    for edge in EDGES:
        if edge["kind"] != "seq":
            continue
        name = f' name="{esc(edge["label"])}"' if edge["label"] else ""
        parts.append(
            f'<bpmn2:sequenceFlow id="{edge["id"]}" sourceRef="{edge["src"]}"'
            f' targetRef="{edge["dst"]}"{name} />'
        )
    parts.append("</bpmn2:process>")

    # --- BPMNDI ---
    parts.append('<bpmndi:BPMNDiagram id="BPMNDiagram_1">')
    parts.append(
        '<bpmndi:BPMNPlane bpmnElement="Collaboration_1" id="BPMNPlane_1">'
    )
    for pool in POOLS:
        parts.append(
            f'<bpmndi:BPMNShape bpmnElement="{pool["id"]}" isHorizontal="true">'
            f'<dc:Bounds x="{pool["x"]}" y="{pool["y"]}" width="{pool["w"]}"'
            f' height="{pool["h"]}" /></bpmndi:BPMNShape>'
        )
        for lane in pool.get("lanes", []):
            parts.append(
                f'<bpmndi:BPMNShape bpmnElement="{lane["id"]}" isHorizontal="true">'
                f'<dc:Bounds x="{pool["x"]}" y="{lane["y"]}" width="{pool["w"]}"'
                f' height="{lane["h"]}" /></bpmndi:BPMNShape>'
            )
    for node in NODES:
        if node["type"] == "task":
            w, h = TASK_W, TASK_H
        elif node["type"] in ("xor", "and", "eventbased"):
            w = h = GW * 2
        else:
            w = h = EVENT_R * 2
        parts.append(
            f'<bpmndi:BPMNShape bpmnElement="{node["id"]}">'
            f'<dc:Bounds x="{node["x"] - w // 2}" y="{node["y"] - h // 2}"'
            f' width="{w}" height="{h}" /></bpmndi:BPMNShape>'
        )
    for edge in EDGES:
        wps = "".join(
            f'<di:waypoint x="{x}" y="{y}" />' for x, y in edge["wp"]
        )
        parts.append(
            f'<bpmndi:BPMNEdge bpmnElement="{edge["id"]}">{wps}</bpmndi:BPMNEdge>'
        )
    parts.append("</bpmndi:BPMNPlane></bpmndi:BPMNDiagram>")
    parts.append("</bpmn2:definitions>")
    return "\n".join(parts)


# ------------------------------- PNG ----------------------------------------


def draw_png(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(CANVAS[0] / 100, CANVAS[1] / 100), dpi=150)
    ax.set_xlim(0, CANVAS[0])
    ax.set_ylim(CANVAS[1], 0)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

    def label(x, y, text, size=9, weight="normal", color="black", ha="center"):
        ax.text(x, y, text, fontsize=size, fontweight=weight, color=color,
                ha=ha, va="center", zorder=6)

    # Пулы и дорожки
    for pool in POOLS:
        ax.add_patch(Rectangle((pool["x"], pool["y"]), pool["w"], pool["h"],
                               fill=False, lw=1.6, ec="black", zorder=2))
        band = 30
        ax.plot([pool["x"] + band] * 2, [pool["y"], pool["y"] + pool["h"]],
                color="black", lw=1.2, zorder=3)
        label(pool["x"] + band / 2, pool["y"] + pool["h"] / 2, pool["name"],
              size=11, weight="bold")
        ax.texts[-1].set_rotation(90)
        for lane in pool.get("lanes", []):
            if lane is not pool["lanes"][0]:
                ax.plot([pool["x"] + band, pool["x"] + pool["w"]],
                        [lane["y"]] * 2, color="black", lw=1.0, zorder=3)
            label(pool["x"] + band / 2, lane["y"] + lane["h"] / 2,
                  lane["name"], size=10)
            ax.texts[-1].set_rotation(90)

    # Узлы
    for node in NODES:
        x, y, ntype = node["x"], node["y"], node["type"]
        if ntype == "task":
            ax.add_patch(FancyBboxPatch(
                (x - TASK_W / 2, y - TASK_H / 2), TASK_W, TASK_H,
                boxstyle="round,pad=0,rounding_size=10",
                fc="#eef4fb", ec="black", lw=1.4, zorder=4))
            wrapped = "\n".join(textwrap.wrap(node["name"], 20))
            label(x, y, wrapped, size=9)
        elif ntype in ("xor", "and", "eventbased"):
            diamond = Polygon([(x, y - GW), (x + GW, y), (x, y + GW),
                               (x - GW, y)], closed=True, fc="#fff7e0",
                              ec="black", lw=1.6, zorder=4)
            ax.add_patch(diamond)
            mark = {"xor": "X", "and": "+", "eventbased": ""}[ntype]
            if mark:
                label(x, y, mark, size=16, weight="bold")
            else:
                ax.add_patch(Circle((x, y), 12, fill=False, ec="black", lw=1.2, zorder=5))
                ax.add_patch(Circle((x, y), 9, fill=False, ec="black", lw=1.0, zorder=5))
            if node["name"]:
                label(x, y + GW + 14, node["name"], size=9)
        else:
            lw = {"start": 1.4, "intermediate": 1.4, "end": 3.2}[ntype]
            ax.add_patch(Circle((x, y), EVENT_R, fc="white", ec="black",
                                lw=lw, zorder=4))
            if ntype == "intermediate":
                ax.add_patch(Circle((x, y), EVENT_R - 3.5, fill=False,
                                    ec="black", lw=1.1, zorder=4))
            if node["id"] == "IntermediateEvent_Timer":
                # иконка часов
                ax.plot([x, x], [y, y + 6], color="black", lw=1.2, zorder=6)
                ax.plot([x, x - 5], [y, y - 3], color="black", lw=1.2, zorder=6)
            wrapped = "\n".join(textwrap.wrap(node["name"], 16))
            label(x, y + EVENT_R + 16, wrapped, size=8.5)

    # Рёбра
    for edge in EDGES:
        wp = edge["wp"]
        color = "#444444" if edge["kind"] == "msg" else "black"
        style = (0, (6, 4)) if edge["kind"] == "msg" else "-"
        for (x1, y1), (x2, y2) in zip(wp, wp[1:-1] + [wp[-1]], strict=False):
            ax.add_patch(FancyArrowPatch(
                (x1, y1), (x2, y2), arrowstyle="-|>" if (x2, y2) == wp[-1] else "-",
                mutation_scale=16, color=color, lw=1.3, linestyle=style,
                zorder=3, shrinkA=0, shrinkB=0))
        if edge["label"]:
            if "lpos" in edge:
                mx, my = edge["lpos"]
                ax.text(mx, my, edge["label"], fontsize=9, ha="center",
                        va="center", style="italic",
                        bbox={"fc": "white", "ec": "none", "pad": 1.2}, zorder=6)
                continue
            (x1, y1), (x2, y2) = wp[0], wp[1]
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if abs(x2 - x1) < 1:  # вертикальный первый сегмент
                mx += 6
            ax.text(mx, my - 10 if abs(x2 - x1) >= 1 else my, edge["label"],
                    fontsize=9, ha="center", va="center", style="italic",
                    bbox={"fc": "white", "ec": "none", "pad": 1.2}, zorder=6)

    fig.savefig(path, dpi=150, bbox_inches=None)
    plt.close(fig)


def main() -> None:
    xml_path = DOCS / "process.bpmn"
    png_path = DOCS / "process.png"
    xml_text = build_xml()
    xml.dom.minidom.parseString(xml_text)  # проверка well-formed
    xml_path.write_text(xml_text, encoding="utf-8")
    draw_png(png_path)
    print(f"Создано: {xml_path}, {png_path}")


if __name__ == "__main__":
    main()
