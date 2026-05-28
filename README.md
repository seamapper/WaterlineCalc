# Kongsberg Waterline Calculator

Python app based on the **Multibeam Advisory Committee (MAC)** waterline worksheet for Kongsberg EM multibeam systems. It translates vessel draft readings into the **Waterline** parameter required by Kongsberg SIS.

## Quick start

```bash
cd Waterline
pip install -r requirements.txt
```

### Desktop app (PyQt)

```bash
python qt_app.py
```

Native window with the same Steps 1–4, tables, and draft profile plot. Updates as you change inputs.

### Build Windows EXE (no console)

Place the icon at `media/mac.ico`, then run:

```bash
python build_exe.py
```

This creates a windowed executable with name:

- `MAC_Waterline_<APP_VERSION>.exe`

`APP_VERSION` is read automatically from `qt_app.py`, so the EXE name updates when version changes.

### Web app (Streamlit)

```bash
streamlit run app.py
```

Opens in your browser with the same workflow as the Excel worksheet.

## What it does

1. **Reference frames** — draft reference vs. mapping system origin
2. **Origin offsets** — height above draft reference and alongship distance from stern
3. **Draft readings** — bow and stern drafts; linear interpolation to the origin
4. **Waterline** — value for SIS (meters, positive **down** from the mapping system origin)

Calculations match the MAC spreadsheet formulas (v2024.02.24).

## Files

| Path | Description |
|------|-------------|
| `qt_app.py` | PyQt desktop user interface |
| `app.py` | Streamlit web user interface |
| `waterline/calculator.py` | Core formulas |
| `waterline/plot.py` | Shared matplotlib plot |
| `data/waterline_worksheet.xlsx` | Original MAC Excel worksheet |

## Feedback

Per the MAC worksheet: mac-help@unols.org

## Reference

- [Dimensional Control — Waterline](https://github.com/oceanmapping/community/wiki/Dimensional-Control#waterline)
