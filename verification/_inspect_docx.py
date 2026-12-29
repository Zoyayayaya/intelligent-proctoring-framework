import re
import zipfile

z = zipfile.ZipFile("docs/report/Intelligent-Proctoring-Technical-Report.docx")
xml = z.read("word/document.xml").decode("utf8")
print("SEQ Figure:", xml.count("SEQ Figure"), "SEQ Table:", xml.count("SEQ Table"))
print("Caption style refs:", xml.count('w:val="Caption"'))
for n in z.namelist():
    if n.startswith("word/header"):
        t = z.read(n).decode("utf8")
        txt = re.sub(r"<[^>]+>", "", t)
        print(n, repr(txt[:160]))
