"""Build the Calc console workbook (openpyxl): Global_Config, Timeline_Matrix
(bar-by-bar "▼" Playhead row, sparklines), Pattern_Step_Grid, Automation_Preview,
Motif_Vault, DJ_Cue_Sheet, Dropdown_Lists and Snapshot_Store."""
from openpyxl import Workbook

from engine.automation import AutomationEngine
from engine.arranger import build_dj_cue_sheet

SHEET_ORDER = ["Global_Config", "Timeline_Matrix", "Pattern_Step_Grid",
                "Automation_Preview", "Motif_Vault", "DJ_Cue_Sheet",
                "Dropdown_Lists", "Snapshot_Store"]


def fill_timeline_matrix(ws, arrangement):
    total = arrangement["total_bars"]
    headers = ["Playhead", "Bar", "Timestamp", "Act_Number", "Energy_Arc",
               "Energy_Sparkline", "Playhead_Action", "Section_Name", "Section_Type",
               "Mood", "Key_Shift", "SFX_Cue"]
    ws.append(headers)
    for i in range(1, total + 1):
        sec = None
        for s in arrangement.get("sections", []):
            if s["bar_start"] <= i <= s["bar_end"]:
                sec = s
                break
        energy = sec["energy"][i - sec["bar_start"]] if sec else 0.5
        ws.append(["\u25bc" if i == 1 else None, i, None, arrangement["act"], energy,
                    None, "NEXT", sec["name"] if sec else None,
                    sec["name"] if sec else None, None, 0, None])


def fill_pattern_grid(ws, pattern_bank):
    ws.append(["Pattern_ID", "Step", "Velocity"])
    for pid, pat in pattern_bank.items():
        for s in pat["steps"]:
            ws.append([pid, s["step"], s.get("vel", 0)])


def fill_automation_preview(ws, values_by_param):
    ws.append(["Param", "CC"])
    for p, vals in values_by_param.items():
        ws.append([p, len(vals)])


def fill_dj_cue_sheet(ws, cues):
    ws.append(["Bar", "Timestamp", "Camelot_Key", "Section_Name", "Energy_Level", "DJ Notes"])
    for c in cues:
        ws.append([c["bar"], c["timestamp"], c["camelot_key"],
                   c["section_name"], c["energy"], c["notes"]])


def build_blueprint_workbook(arrangement=None, blueprint=None, cues=None):
    """Build the full Calc console workbook."""
    if arrangement is None:
        from engine.arranger import build_arrangement
        arrangement = build_arrangement(64)
    if cues is None:
        cues = build_dj_cue_sheet(arrangement)
    wb = Workbook()
    ws = wb.active
    ws.title = "Global_Config"
    ws.append(["Rave Arrangement Console"])
    for s in arrangement.get("sections", []):
        ws.append([s["name"], s["bar_start"], s["bar_end"]])

    ws_t = wb.create_sheet("Timeline_Matrix")
    fill_timeline_matrix(ws_t, arrangement)

    ws_p = wb.create_sheet("Pattern_Step_Grid")
    if blueprint and blueprint.get("pattern_bank"):
        fill_pattern_grid(ws_p, blueprint["pattern_bank"])

    ws_a = wb.create_sheet("Automation_Preview")
    eng = AutomationEngine(total_bars=arrangement["total_bars"])
    values = eng.all_param_values()
    fill_automation_preview(ws_a, values)

    ws_m = wb.create_sheet("Motif_Vault")
    ws_m.append(["Hook", "303", "Drum"])

    ws_c = wb.create_sheet("DJ_Cue_Sheet")
    fill_dj_cue_sheet(ws_c, cues)

    for name in ("Dropdown_Lists", "Snapshot_Store"):
        wb.create_sheet(name).append(["Item", "Value"])

    return wb
