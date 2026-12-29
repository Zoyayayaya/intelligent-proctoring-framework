# Report Build

The report is generated from one content model, so the Word file and the PDF
cannot drift apart.

```powershell
python docs\report\build\build.py
```

Outputs:

- `docs/report/Intelligent-Proctoring-Technical-Report.docx` — editable
- `docs/report/Intelligent-Proctoring-Technical-Report.pdf` — 45 pages, A4

Structure:

```text
docs/report/build/
  model.py           block model shared by both renderers
  content_front.py   cover, certificate, declaration, acknowledgements, abstracts
  content_ch1_3.py   chapters 1-3
  content_ch4_5.py   chapters 4-5
  content_ch6_7.py   chapters 6-7
  content_ch8_10.py  chapters 8-10 + references marker
  content_back.py    references, appendices A-D
  postprocess.py     reference repair and sequential renumbering
  render_docx.py     Word renderer
  render_html.py     print HTML renderer (source for the PDF)
  build.py           orchestration, page map and PDF footer stamping
```

Figures are produced separately:

```powershell
& $venv\Scripts\python.exe docs\report\figures\make_figures.py
```

The PDF is printed with headless Edge, then page labels are stamped with
ReportLab. The table of contents in the Word file is a real Word field; open the
document, select the contents and press F9 if Word does not update it on open.

A few tables and diagrams are intentionally suppressed in `build.py` to keep the
core within the page target. They remain in the content modules and can be
restored by removing the entries from `drop_tables` and `drop_figures`.
