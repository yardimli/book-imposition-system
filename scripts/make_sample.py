"""Create a small, clearly identified vector sample for exercising the UI."""
from pathlib import Path
import pikepdf

PT=72/25.4
root=Path(__file__).resolve().parents[1]
pdf=pikepdf.Pdf.new()
serif=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font,Subtype=pikepdf.Name.Type1,BaseFont=pikepdf.Name('/Times-Roman')))
sans=pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font,Subtype=pikepdf.Name.Type1,BaseFont=pikepdf.Name.Helvetica))
titles=['The art of making','A note to the reader','Beginnings','The blank page','A little patience','Finding a rhythm','Working with care','Room for discovery','A new perspective','Small details','Bringing it together','Made to last']
for i,title in enumerate(titles):
    p=pdf.add_blank_page(page_size=(130*PT,195*PT));p.trimbox=p.mediabox;p.bleedbox=p.mediabox
    p.obj.Resources=pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=serif,F2=sans))
    chunks=['q','0.25 0.38 0.58 rg','BT /F2 7 Tf 40 507 Td (FOLIO / SAMPLE INTERIOR) Tj ET','0.76 0.81 0.89 RG 0.5 w 40 492 m 328 492 l S','0.16 g',f'BT /F1 25 Tf 40 448 Td ({title}) Tj ET']
    if i==0:
        chunks += ['BT /F1 12 Tf 40 420 Td (Notes on thoughtful craft.) Tj ET','0.91 0.94 0.98 rg 40 156 288 226 re f','0.40 0.53 0.71 RG 1 w 89 200 93 140 re S 189 200 93 140 re S','0.16 g BT /F2 8 Tf 40 119 Td (A numbered proof for your print workflow.) Tj ET']
    else:
        lines=['Good work begins with a clear idea and a little space.', 'Each page is a place to pause, consider, and begin again.', '', 'This sample interior helps you check page order,', 'sheet dimensions, and front-to-back placement.', 'Print a proof before running a complete book.', '', 'Keep the sheets in order, with their fronts facing up.', 'Cut the cells and assemble the piles in reading order.', 'The page numbers should follow one another.', '', 'Original artwork stays as PDF objects. Text remains', 'text, and the small details keep their sharp edges.', '', 'The right layout gives every page room to belong.']
        for j,line in enumerate(lines):chunks.append(f'BT /F1 10 Tf 40 {411-j*17} Td ({line}) Tj ET')
    chunks += ['0.5 g',f'BT /F2 8 Tf 178 29 Td ({i+1:02}) Tj ET','Q']
    p.obj.Contents=pdf.make_stream('\n'.join(chunks).encode('ascii'))
pdf.save(root/'sample-interior.pdf')
print('Created 12-page sample interior (130 x 195 mm).')
