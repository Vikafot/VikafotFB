"""Единая спецификация BPMN-диаграммы «Обработка заявления абитуриента».

Используется генераторами .bpmn (с BPMNDI) и PNG из одной системы координат
(BPMN-стиль: y вниз, пиксели).
"""

POOLS = [
    {
        "id": "Participant_Applicant",
        "name": "Абитуриент",
        "x": 20, "y": 20, "w": 1660, "h": 120,
        "blackbox": True,
    },
    {
        "id": "Participant_Commission",
        "name": "Приёмная комиссия",
        "x": 20, "y": 180, "w": 1660, "h": 880,
        "lanes": [
            {"id": "Lane_TS", "name": "Технический секретарь", "y": 180, "h": 240},
            {"id": "Lane_KM", "name": "Приёмная комиссия", "y": 420, "h": 200},
            {"id": "Lane_SYS", "name": "Система", "y": 620, "h": 440},
        ],
    },
]

TASK_W, TASK_H, EVENT_R, GW = 160, 80, 18, 25

# type: task | start | intermediate | end | xor | and | eventbased
NODES = [
    {"id": "StartEvent_1", "type": "start", "name": "Заявка подана",
     "lane": "Lane_SYS", "x": 200, "y": 840},
    {"id": "Activity_Register", "type": "task", "name": "Зарегистрировать заявление",
     "lane": "Lane_SYS", "x": 360, "y": 840},
    {"id": "Activity_Check", "type": "task", "name": "Проверить комплектность документов",
     "lane": "Lane_SYS", "x": 560, "y": 840},
    {"id": "Gateway_X1", "type": "xor", "name": "Комплект документов полный?",
     "lane": "Lane_SYS", "x": 720, "y": 840},
    {"id": "Activity_Rework", "type": "task", "name": "Вернуть на доработку",
     "lane": "Lane_TS", "x": 720, "y": 300},
    {"id": "Gateway_EventBased", "type": "eventbased", "name": "",
     "lane": "Lane_SYS", "x": 880, "y": 700},
    {"id": "IntermediateEvent_Resubmit", "type": "intermediate",
     "name": "Заявление переподано", "lane": "Lane_SYS", "x": 1000, "y": 660},
    {"id": "IntermediateEvent_Timer", "type": "intermediate", "name": "30 дней",
     "lane": "Lane_SYS", "x": 1000, "y": 760},
    {"id": "Activity_Close", "type": "task", "name": "Закрыть заявление по сроку",
     "lane": "Lane_SYS", "x": 1180, "y": 760},
    {"id": "EndEvent_Deadline", "type": "end", "name": "Закрыто по истечении срока",
     "lane": "Lane_SYS", "x": 1330, "y": 760},
    {"id": "Gateway_P1", "type": "and", "name": "", "lane": "Lane_SYS",
     "x": 840, "y": 840},
    {"id": "Activity_Review", "type": "task",
     "name": "Рассмотреть заявление и принять решение", "lane": "Lane_KM",
     "x": 1000, "y": 520},
    {"id": "Activity_Score", "type": "task",
     "name": "Рассчитать баллы индивидуальных достижений", "lane": "Lane_SYS",
     "x": 1000, "y": 840},
    {"id": "Gateway_P2", "type": "and", "name": "", "lane": "Lane_SYS",
     "x": 1180, "y": 840},
    {"id": "Gateway_X2", "type": "xor", "name": "Рекомендовано к зачислению?",
     "lane": "Lane_SYS", "x": 1300, "y": 840},
    {"id": "Activity_Order", "type": "task", "name": "Издать приказ о зачислении",
     "lane": "Lane_SYS", "x": 1440, "y": 840},
    {"id": "EndEvent_Admitted", "type": "end", "name": "Зачислено",
     "lane": "Lane_SYS", "x": 1580, "y": 840},
    {"id": "Activity_NotifyReject", "type": "task", "name": "Уведомить об отказе",
     "lane": "Lane_SYS", "x": 1440, "y": 960},
    {"id": "EndEvent_Rejected", "type": "end", "name": "Заявление отклонено",
     "lane": "Lane_SYS", "x": 1580, "y": 960},
]

# kind: seq | msg; wp — явные путевые точки (включая концы на границах фигур)
EDGES = [
    {"id": "Flow_1", "kind": "seq", "src": "StartEvent_1", "dst": "Activity_Register",
     "label": "", "wp": [(218, 840), (280, 840)]},
    {"id": "Flow_2", "kind": "seq", "src": "Activity_Register", "dst": "Activity_Check",
     "label": "", "wp": [(440, 840), (480, 840)]},
    {"id": "Flow_3", "kind": "seq", "src": "Activity_Check", "dst": "Gateway_X1",
     "label": "", "wp": [(640, 840), (695, 840)]},
    {"id": "Flow_4", "kind": "seq", "src": "Gateway_X1", "dst": "Activity_Rework",
     "label": "Нет", "wp": [(720, 815), (720, 340)]},
    {"id": "Flow_5", "kind": "seq", "src": "Gateway_X1", "dst": "Gateway_P1",
     "label": "Да", "wp": [(745, 840), (815, 840)]},
    {"id": "Flow_6", "kind": "seq", "src": "Activity_Rework",
     "dst": "Gateway_EventBased", "label": "",
     "wp": [(800, 300), (880, 300), (880, 675)]},
    {"id": "Flow_7", "kind": "seq", "src": "Gateway_EventBased",
     "dst": "IntermediateEvent_Resubmit", "label": "",
     "wp": [(905, 700), (982, 662)]},
    {"id": "Flow_8", "kind": "seq", "src": "Gateway_EventBased",
     "dst": "IntermediateEvent_Timer", "label": "",
     "wp": [(905, 700), (982, 758)]},
    {"id": "Flow_9", "kind": "seq", "src": "IntermediateEvent_Resubmit",
     "dst": "Activity_Register", "label": "Переподано",
     "wp": [(1000, 642), (1000, 600), (860, 600), (860, 200), (360, 200), (360, 800)]},
    {"id": "Flow_10", "kind": "seq", "src": "IntermediateEvent_Timer",
     "dst": "Activity_Close", "label": "", "wp": [(1018, 760), (1100, 760)]},
    {"id": "Flow_11", "kind": "seq", "src": "Activity_Close",
     "dst": "EndEvent_Deadline", "label": "", "wp": [(1260, 760), (1312, 760)]},
    {"id": "Flow_12", "kind": "seq", "src": "Gateway_P1", "dst": "Activity_Review",
     "label": "", "wp": [(840, 815), (840, 520), (920, 520)]},
    {"id": "Flow_13", "kind": "seq", "src": "Gateway_P1", "dst": "Activity_Score",
     "label": "", "wp": [(865, 840), (920, 840)]},
    {"id": "Flow_14", "kind": "seq", "src": "Activity_Review", "dst": "Gateway_P2",
     "label": "", "wp": [(1080, 520), (1180, 520), (1180, 815)]},
    {"id": "Flow_15", "kind": "seq", "src": "Activity_Score", "dst": "Gateway_P2",
     "label": "", "wp": [(1080, 840), (1155, 840)]},
    {"id": "Flow_16", "kind": "seq", "src": "Gateway_P2", "dst": "Gateway_X2",
     "label": "", "wp": [(1205, 840), (1275, 840)]},
    {"id": "Flow_17", "kind": "seq", "src": "Gateway_X2", "dst": "Activity_Order",
     "label": "Да", "wp": [(1325, 840), (1360, 840)]},
    {"id": "Flow_18", "kind": "seq", "src": "Activity_Order",
     "dst": "EndEvent_Admitted", "label": "", "wp": [(1520, 840), (1562, 840)]},
    {"id": "Flow_19", "kind": "seq", "src": "Gateway_X2", "dst": "Activity_NotifyReject",
     "label": "Нет", "wp": [(1300, 865), (1300, 960), (1360, 960)]},
    {"id": "Flow_20", "kind": "seq", "src": "Activity_NotifyReject",
     "dst": "EndEvent_Rejected", "label": "", "wp": [(1520, 960), (1562, 960)]},
    {"id": "MF_1", "kind": "msg", "src": "Participant_Applicant",
     "dst": "StartEvent_1", "label": "Подать заявление",
     "wp": [(200, 140), (200, 822)]},
    {"id": "MF_2", "kind": "msg", "src": "Activity_Rework",
     "dst": "Participant_Applicant", "label": "Уведомить о доработке",
     "lpos": (830, 170), "wp": [(720, 260), (720, 140)]},
    {"id": "MF_3", "kind": "msg", "src": "Participant_Applicant",
     "dst": "IntermediateEvent_Resubmit", "label": "Переподать заявление",
     "wp": [(1120, 140), (1120, 660), (1018, 660)]},
    {"id": "MF_4", "kind": "msg", "src": "EndEvent_Deadline",
     "dst": "Participant_Applicant", "label": "Уведомить о закрытии",
     "wp": [(1330, 742), (1330, 140)]},
    {"id": "MF_5", "kind": "msg", "src": "EndEvent_Admitted",
     "dst": "Participant_Applicant", "label": "Уведомить о зачислении",
     "wp": [(1580, 822), (1580, 140)]},
    {"id": "MF_6", "kind": "msg", "src": "EndEvent_Rejected",
     "dst": "Participant_Applicant", "label": "Уведомить об отказе",
     "lpos": (1540, 560), "wp": [(1598, 960), (1650, 960), (1650, 140)]},
]

MESSAGES = {
    "Msg_Submit": "Подать заявление",
    "Msg_Rework": "Уведомить о доработке",
    "Msg_Resubmit": "Переподать заявление",
    "Msg_Deadline": "Уведомить о закрытии",
    "Msg_Admitted": "Уведомить о зачислении",
    "Msg_Rejected": "Уведомить об отказе",
}

EVENT_MESSAGE_REFS = {
    "StartEvent_1": "Msg_Submit",
    "IntermediateEvent_Resubmit": "Msg_Resubmit",
}

MESSAGE_FLOW_REFS = {
    "MF_1": "Msg_Submit",
    "MF_2": "Msg_Rework",
    "MF_3": "Msg_Resubmit",
    "MF_4": "Msg_Deadline",
    "MF_5": "Msg_Admitted",
    "MF_6": "Msg_Rejected",
}

CANVAS = (1700, 1080)
