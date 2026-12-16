# Python body for execute(runtime="python", artifacts=true).
import base64
import io
import pandas as pd
from scipy.stats import linregress
import matplotlib.pyplot as plt
from docx import Document
from pptx import Presentation
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

rows = [{"doi": f"10.0000/demo-{i % 600}", "year": 2020 + i % 6} for i in range(1000)]
unique = pd.DataFrame(rows).drop_duplicates("doi")
counts = unique.groupby("year").size()
assert counts.tolist() == [100] * 6
fit = linregress([1, 2, 3, 4], [2, 4, 6, 8])
assert fit.slope == 2


async def export(name, buffer):
    await tools["save_artifact"](
        name=name, content=base64.b64encode(buffer.getvalue()).decode()
    )


buf = io.BytesIO()
unique.to_excel(buf, index=False, engine="openpyxl")
assert len(pd.read_excel(io.BytesIO(buf.getvalue()))) == 600
await export("artikel.xlsx", buf)
fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
counts.plot.bar(ax=ax, color="#036b65", rot=0)
ax.set(title="Artikel unik per tahun (data sintetis)", xlabel="Tahun", ylabel="Artikel")
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=120)
plt.close(fig)
await export("grafik.png", buf)
doc = Document()
doc.add_heading("Uji pengolahan artikel", 0)
doc.add_paragraph("Data sintetis memuat 1.000 baris dan 600 DOI unik.")
doc.add_picture(io.BytesIO(buf.getvalue()))
out = io.BytesIO()
doc.save(out)
await export("ringkasan.docx", out)
out = io.BytesIO()
pdf = Canvas(out)
pdf.drawString(60, 780, "Uji data sintetis | 1.000 baris, 600 DOI unik")
pdf.showPage()
pdf.save()
assert "600 DOI" in PdfReader(io.BytesIO(out.getvalue())).pages[0].extract_text()
await export("ringkasan.pdf", out)
slides = Presentation()
slide = slides.slides.add_slide(slides.slide_layouts[6])
slide.shapes.add_picture(io.BytesIO(buf.getvalue()), 400000, 800000, width=8200000)
out = io.BytesIO()
slides.save(out)
await export("grafik.pptx", out)
print(json.dumps({"rows": len(rows), "unique": len(unique), "slope": fit.slope}))
